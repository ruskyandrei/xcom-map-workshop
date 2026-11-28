### The registers say what is true: KB-16 out, the findings register's open list gone over

The fixes batch plan's part G, for the two registers.

- **KB-16 out** of [KNOWN-BUGS.md](../../KNOWN-BUGS.md): a map pack's zip naming folders of the computer that made it
  was fixed on 20 and 22 November and has been in every release since 0.7.0, while its entry still said "in no
  release yet". The caveat for zips made by 0.6.0 or before stays in the release notes that carry it.
- **The findings register's "Open now" list** ([findings-register.md](../../research/findings-register.md)) gone over
  for entries whose work was built since:
  - F-167 (a blended ground look drawn in one texture) pointed at KB-25, fixed and out on 27 November: marked fixed;
  - F-168 (what the game's picture holds that the editor's doesn't): mostly built by the game-likeness plan, the
    decals left with a plan of their own;
  - F-183 (a lightmap material per part): its stale "Open" clause dropped, fixed by the game-likeness plan's B2;
  - T-42 (custom visible walls and terrain): built since as made walls, floors and ground (19 November);
  - T-31 and T-32 (pieces from other maps): built since, in the Add panel (13 November).
  The batch's own fixes were marked as each merged (T-37, F-84, F-154, F-71, F-148, F-165, F-172, F-234, F-235,
  F-245, F-246), and its game runs (EXP-101, EXP-102) verified F-172, F-245, F-246 and F-165.

Checked with the `repo` suite. Nothing else changed.
