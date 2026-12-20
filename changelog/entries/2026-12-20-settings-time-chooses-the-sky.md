### `mapmaker settings time --sky` chooses the dome behind the map

An agent could set a map's hour but not its sky: the Map settings window's Sky row (the map's own dome, one that
follows the light, or one of the game's maps' skies) had no command, so a New map set to midday kept the Bar's night
dome behind its day light, stars and moon in every low view. `mapmaker settings time <key> <hours> --sky follow`
(or `own`, or words of one sky's label, group or map) now picks the row's option as a user's pick in its list makes
it, before the page saves, and the saved `sun.dome` is held to the choice (`sky` note, or an error when it differs).
`mapmaker settings show` says the sky under the time of day. [map_settings.py](../../tools/mapmaking/map_settings.py)
(`sky_option`, `choose_sky`, `sky_choice`, `sky_words`).

- **Checked:** `mapmaker` suite `-k map_settings` (new: the choice by words, ambiguous and unknown words refused with
  the choices named, the row picked once and refused where the map has no dome of its own or offers it greyed, the
  saved sky held to the choice, `at_time` with a sky) and `-k skill_texts`. On a New map in a workspace,
  `--sky follow` at 11:00 saved `sun.dome` following the light (the truck stop's day dome at that hour) and the
  editor's Game look drew it.
- **For agents:** `mapmaker settings time --help` lists `--sky`; the skill's
  [light-weather.md](../../tools/mapmaking/skill/references/light-weather.md) and
  [base-map.md](../../tools/mapmaking/skill/references/base-map.md) say a New map's day needs
  `--sky follow`, and `mapmaker settings show <key>` names the sky saved.
- **Known gaps:** a dome's key `<map>|<actor>` can't pass through the `.cmd` launcher (it mangles `|`): name a sky by
  the words of its label or map.
