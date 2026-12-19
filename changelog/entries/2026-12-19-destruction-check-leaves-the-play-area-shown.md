### The destruction check puts the play area back after B on a prop that has nothing to break into

The `whole` browser run had stopped at `play-area` (`{'visible': False, 'parts': 3, 'off': 0}`) since the
disappearing prop's check came in on 17 December (main's `9ba5be2a`, before 0.11.1). That check
([`browser_editing_tools.py`](../../tools/viewer/tests/browser_editing_tools.py) `check_disappearing_prop`, part of
`destruction`) presses B with the moving van's door picked, to show B breaks nothing of the van. With nothing to
break, B is the play area's key ([`navigation.js`](../../tools/viewer/web/navigation.js), unchanged then and now),
so the play area stayed hidden for every check after it, and `play-area` found it so. Nothing in the page was wrong.

The check now also holds what B did there: the edit state unchanged, the play area switched and nothing else; it
presses B again and finds the play area as it was.

Checked: main's code (a scratch worktree of `be6a07f9`) fails `whole` at `play-area` the same way without this change
and passes with it (50 checks ran, 6 skipped, the same on the branch). A test only: no agent behaviour changes.
