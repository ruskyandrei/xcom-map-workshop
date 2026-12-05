### The guide's EXALT view: the list, the minimum the Build holds to, and the waves

The EXALT stages plan's words (Part E), on the exalt-missions branch.

**The guide** ([guide.html](../../tools/release/guide/guide.html)):
- **The EXALT view section:**
  - a new picture, `exalt-list`, of a data recovery added to the Bar with its landing, its first hold area and two
    points of its first stage placed. Its legend explains the list's head, a part placed and one still to place (a
    hold area at its donor's size), Add for the arrays, a stage's row and +, a stage with no point, the placed hold
    area and a point in its stage's colour;
  - the Build refusing an EXALT mission short of the list's parts, an added mission's parts undrawn until placed, a
    unit a point, and a covert extraction's waves (Wave 1 to Wave 5, Long War's turns and plain Enemy Within's
    triggers);
  - the reinforcement point's legend line (stage colours), the Liquor Store's picture of its waves, an array calling
    a wave, and a point's panel and Stage list;
  - the gone wave set list and Points onto the map taken out.
- **The Missions window:** its chip "7 to place".
- **The limits:** EXALT reinforcement points can be added, copied and deleted, and the Build refuses an EXALT mission
  short of its list.
- **Pictures retaken:** `missions`, `exalt`, `exalt-landing` (the points in their stages' colours) and `exalt-arrays`.

**The shot script** ([take_shots.py](../../tools/release/guide/take_shots.py)):
- the new `exalt-list` shot, after `missions`, placing through the list's own buttons and clicks;
- the Missions shot placing the landing by its row's Place and expecting "7 to place";
- the Liquor Store shot marking the list's waves.
- It needs the Bar exported at 56.

**The game-test skill** ([SKILL.md](../../.claude/skills/game-test/SKILL.md)) says how to check a stage's points by its
first wave, and when a covert extraction's waves come under Long War.

Checked:
- `take_shots.py --only missions,exalt-list,exalt,exalt-arrays` on a test server, with every picture looked at and
  compared (`guide_tools.py compare`);
- the page rendered (`guide_tools.py look`);
- the repo and release suites.
