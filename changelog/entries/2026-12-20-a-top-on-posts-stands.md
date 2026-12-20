### `check project` takes a top on posts, on a column or on a wall along one side as standing

Fixes KB-204's second half (F-981), and so KB-204: it comes out of the known bug register. The support part of
`mapmaker check project` took a box as support only where it alone covered a fifth of the thing's footprint. So a
deck's plate on four post models of its own failed the check with a `floats` error, "nothing under it", while the
build stood it and `check play` walked onto it.

Now a thing stands when what is under it holds it up together
([project_checks.py](../../tools/mapmaking/project_checks.py) `held_by`). The boxes whose tops are at its bottom (8
under it to 30 into it) count, each a surface or a thing that stands itself. They hold it when they cover a fifth of
its footprint between them. They also hold it when the box round where they meet it holds its middle: posts at its
corners, a column under its middle, legs at its two ends. Or they run along the whole of one side, a side at least
half its longer one: a wall along one edge, posts at the two ends of a side. A post at one corner, a column off to a
side, a stub of wall at an edge's middle, or nothing at all holds nothing up, and the thing floats as before.
Things are checked lowest first. A thing that hangs from what it holds (a post hanging from the top it stands under,
as a lamp from a ceiling) vouches for nothing. The old rule is one of these ways, so nothing that stood before floats
now. A truck's roof resting along the whole of one edge on its side now stands. Before, a strip that narrow left it
to judge as `support-source`, and moved off its source's place it floated. The part's help in `mapmaker check
project --help` says the rule.

Checked: [test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py) `Checks`. A top stands on four
posts at its corners, on one column under its middle, on a wall along any one edge, and on two blocks covering a
fifth between them. It floats with the same posts 56 short, on posts that stand on nothing, on the column at a
corner, on a stub of wall, with a wall 20 under it, on one block alone, and with nothing under it. Each case failed
before the fix. The recorded test had scaled its posts as if the fixture's box were 96 high, not 64, so they stood
56 short of the top; it is now made with posts 168 high. [test_project_checks.py](../../tools/mapmaking/tests/test_project_checks.py)'s
truck now has its roof standing, and the run report's test keeps a `support-source` with the roof 12 over the side,
as in its source map.

Agent use: `mapmaker check project <key>` (its `support` part) is the same command. A generator that stands a top on
post models of its own, `d.model(...)` for each, gets no `floats` error now. The command's help names the rule;
the shipped skill names no workaround for KB-204, so nothing in it changes.
