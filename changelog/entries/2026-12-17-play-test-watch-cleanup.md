### Finish Play test workers before removing temporary installs

The [Play fixture](../../tools/viewer/tests/viewer_fixtures.py) now stops and joins each
player's final background watch before removing the temporary game. A watch restoring
configuration could write the install ledgers during removal, leaving the directory
nonempty on Windows. Tests that check a completed restoration still wait for it explicitly.

The [regression test](../../tools/viewer/tests/test_play.py) left a watch waiting for a
simulated game to start. It failed before the fix and passed afterwards, along with the
Play, play name and squad tests, including the original cleanup failure. This only affects
test teardown. The installed editor, agent commands and game behaviour are unchanged.
