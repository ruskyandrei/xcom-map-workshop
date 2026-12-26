# EXP-248 · The two middle shots on the Red Cut Quarry office

26 December 2026 · LWR 3 · F-1061

## Reproduction

The dispatch office has a sign across four roof positions. The original
landed and crash packages (project revisions 7 and 6) both gave low east
cover and two leans at (73, 51–54, 14). Against (64, 52, 7) and (62, 52, 7)
on the lower bench, only the two ends could see out. Each used the lean
around its end of the sign. The two middle positions failed in both
directions. A failed outward trace crossed from column 73 to 72 at level 15.

In a [hidden battle](../../tools/skills/game-test/SKILL.md) on the baked
landed map, a soldier on (73, 52, 14) had no Standard Shot against a
Sectoid on (64, 52, 7). Moving the same soldier to (73, 53, 14) gave
the same result. At (73, 54, 14) the shot card offered 81% against that
Sectoid at a height difference of seven levels. All three checks took
place on turn one without firing.

## Change

The sign is a made shape with a single solid. Its top is 66 units above
the standing floor. The [sight test](../../tools/bake/tile_sight.py)
and the cover test read different flags. Switched off only Blocks sight
on `XComLevelActor_1046_copy588` in each project. Kept its drawing,
collision box, walking, cover and cutaway settings.

## Repeat the check

On a fresh build, substitute the workspace key and repeat for rows 51–54.

```text
mapmaker tactical pair <key> --from 73 52 14 --to 64 52 7 --both-directions --json
```

Check `standingVisible` in addition to `los`. The middle two should
have a shot even with the rest of the row occupied. On the return shot,
look for low cover. The closer (66, 52, 7) should still be hidden from
the roof by the drop. The indoor (74, 51, 11) should remain hidden both
ways. Compare stops, soldier links, cover words and cover locations
across the entire map before and after the change.

## Package results

Both quick builds passed the comparisons. Each middle position had
standing sight to both lower targets with the other three roof spots
occupied. In each package only 12 tile flag words changed, all sight
bits along the sign. The landed map kept 6,410 stops and the crash
map kept 6,401. Both kept every soldier link and cover location.

For each middle shooter, compared all 74 legal stops on level 7
in columns 60–66 and rows 46–59. The intact map predicted 63 new
shots and no losses per shooter on each variant.

## Battle after the change

Repeated the landed battle on the quick build with the same landing,
squad and target tile. The Standard Shot card offered 81% from each
middle position and 81% from the end control. The middle shots showed
10.2 tiles, the control 10.4, all at height difference seven. The
target flag identified the same Sectoid in all three views. Neither
run fired a shot. Both lab sessions closed with matching before and
after file manifests. The crash site was checked offline only.

The wider audit still flags placement and cover issues. It predicts
a lost descent at (73, 56, 14) and flags a Scout collectible on two
floors in both packages. The original packages have the same
startup order and building floor memberships. These checks do not
establish how the ladder or cutaway behaves in battle.
