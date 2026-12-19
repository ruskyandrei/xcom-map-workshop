### The repo suite fails on a merge conflict's markers left in a file

A merge that stopped on a conflict once had its markers committed and amended out at once; nothing caught it. The
`repo` suite now does.

- **What it checks.** [test_conflict_markers.py](../../tools/repo/tests/test_conflict_markers.py) reads every text
  file Git has or would add (the files `test_repo.files()` gives) and names the file and the line of each conflict
  marker: a line starting with seven `<`, seven `>` or seven `|` (diff3's base) followed by a space or nothing,
  wherever it stands, and a line of seven `=` alone between an opening marker and its closing one (alone it is a
  Markdown heading's underline, and is let be). A document that shows the markers on purpose is listed by name in
  its `ON_PURPOSE`; none does today, and a test holds each name listed there to a file that shows one.
- **Checked** with `python -B tools/run_tests.py repo -k Conflict`: the repository holds none, and the check finds
  each form (a two-sided block, a diff3 block with CRLF endings, a closing marker left alone) and none of the look-alikes
  (a heading's underline, a nested quote, eight `<`, a marker inside a line or indented).
- **Agent use.** None in the installed editor: this guards the repository, not the editor. An agent working on the
  repository finds it as any `repo` check, in `python -B tools/run_tests.py repo`, before a commit.
