### The guide's Invisible ladders section, and the READMEs

Stage L6 of the invisible ladder plan.

[guide.html](../../tools/release/guide/guide.html) gains **Invisible ladders**, after Cover blocks and invisible
floors, with a new picture [invisible-ladder.webp](../../tools/release/guide/shots/invisible-ladder.webp) (one beside
the bar's own ladder, picked, set to Drain pipe). Its legend covers the column, the top handle, the end tiles, the
animation, the height and what the game does there. The section also says:
- how to place one;
- the height in the snap setting's steps, from 64 to 2048 units;
- that it moves, copies, groups, goes in prefabs, mirrors by place and facing, and dims the Size tool;
- what the Build makes of it;
- what to know about it;
- which to reach for: a game ladder sized with the Size tool where one should be seen, this where nothing should.

The guide's other mentions of the editor's invisible pieces now name it: the contents, the cover section's opening,
"Add a way up", the Size tool's list, the Mirror table, the Add panel's kinds, what goes in a prefab, and the prefab
builder.

[take_shots.py](../../tools/release/guide/take_shots.py) has a new shot, `invisible-ladder`; no other picture was
retaken. The README's list names invisible floors and ladders with the cover blocks.
[tools/viewer/README.md](../../tools/viewer/README.md) describes the Invisible kind's third piece.

Checked:
- the shot taken on a test server and looked at;
- the published page photographed at the section (`guide_tools.py look`);
- the viewer suite's guide tests, and all suites on the branch.

The last release's zip still has the earlier guide, and the guide page republishes only when main is pushed.
