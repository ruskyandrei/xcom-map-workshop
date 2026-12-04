### A test squad whose heavy fires LWR v3's rocket, and the game-test skill's rocket and blast lines (EXP-120)

- [squad_lwr3_rocket.txt](../../tools/viewer/tests/squad_lwr3_rocket.txt): the default test squad with its heavy
  carrying LWR v3's rocket launcher (`eItem_ExaltRocketLauncher`, item 218, as a second large item) and the
  `ePerk_FireRocket` perk; on LWR v3 the default squad's heavy has no rocket (its large item 7 is a Gauss autorifle).
- The [game-test skill](../../.claude/skills/game-test/SKILL.md): firing a rocket (the squad above; on LWR v3 an aim at
  the storey above the shooter is raised by `Mouse_Scroll_Up` in the rocket's view), a blast with no soldier
  (`ExplodeIt <radius> <damage> <world damage>`), and taking pictures of a made floor by `aim` against a picture before
  the hit, since the cutaway can hide one in a look-at's picture.
- Checked in EXP-120 run A ([the note](../../research/experiments/EXP-120-holding-floors.md)), which also reproduced
  KB-54 (F-294 brought up to date).
