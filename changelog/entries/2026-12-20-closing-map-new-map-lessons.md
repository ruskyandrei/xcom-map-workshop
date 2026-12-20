### What the closing test map taught of the New map, ground skins and plants, in the skill and the known bugs

The asset library plan's closing test map, a small walled desert yard made on a New map in a scratch workspace with
`mapmaker` alone, met three things the editor does not do and two the skill did not say:

- **KB-155** ([KNOWN-BUGS.md](../../KNOWN-BUGS.md), [F-872](../../research/findings-register.md)): made ground laid
  over a New map's floor as a floor, or in place of its deleted plates, leaves the build with no stored soldier link
  (`start-cut-off` on 825 of 831 tiles); the Build links new floors only on cleared maps. The workaround, used on the
  map: keep the plates and lay the ground over them as a skin with its Floor flag off, 2 units over their drawn top.
- **KB-156**: a New map starts no background sound and takes none.
- **KB-157**: no `mapmaker` command forecasts what a map's own assets will weigh before its build (the Build options
  window does); the map's forecast was read from the page's answer.
- The skill: [ground.md](../../tools/mapmaking/skill/references/ground.md) (the New map's ground skin and its check),
  [base-map.md](../../tools/mapmaking/skill/references/base-map.md) (the skin; what a New map lacks: a bed, movable
  starter pods; Long War's 29 tiles from the landing), [missions.md](../../tools/mapmaking/skill/references/missions.md)
  (a New map takes no bed), [models.md](../../tools/mapmaking/skill/references/models.md) (a plant whose boxes fill it
  turns by quarter turns, as every cover piece; `side-no-cover` caught cacti turned 40 and 120 degrees).

- **Checked:** quick builds of the map and of a bare New map of the same size, `mapmaker check build` on each (6,422
  stored links bare, none with the ground as a floor, the bare map's own 18 seams or fewer with the skin), `check
  cover` before and after the cacti were squared; the `repo` suite and `mapmaking -k skill_texts`.
- **For agents:** the lessons are in the shipped skill, each with the `mapmaker` check that shows it.
- **Known gaps:** not seen in the game; the game run of the closing map is to confirm the skin plays as the plates.
