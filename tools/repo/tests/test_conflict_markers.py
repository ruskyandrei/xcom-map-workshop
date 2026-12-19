"""No merge conflict is committed: no text file Git has or would add holds a conflict's marker lines.

A merge that stops on a conflict writes, in the file, a line `<<<<<<< <ours>`, the one side, a line `=======` alone,
the other side and a line `>>>>>>> <theirs>` (with `||||||| <base>` and the base's lines before the `=======` in the
diff3 style). One such block was once committed in a merge and amended out at once: this test names the file and the
line of any that is left.

- A line that starts with seven `<`, seven `>` or seven `|`, then a space or nothing, is a marker wherever it stands.
- A line of seven `=` alone is one only between an opening marker and its closing one (alone, it is a Markdown
  heading's underline or a ruler).
- A document that shows such markers on purpose is listed by name in ON_PURPOSE (none does today).

The files are test_repo.files()'s: tracked, and untracked ones Git would add. Without Git the test is skipped.
"""
import re
import unittest

from test_repo import REPO, files, text

# (written in halves, so that this file holds no marker line itself)
OPEN, BASE, CLOSE = '<' * 7, '|' * 7, '>' * 7
MIDDLE = '=' * 7
MARKER = re.compile(r'^(%s|%s|%s)(?: |$)' % (re.escape(OPEN), re.escape(BASE), re.escape(CLOSE)))
# documents that show conflict markers on purpose (repository paths, forward slashes)
ON_PURPOSE = frozenset()


def markers(name, data):
    """['<name>:<line>: <what>'] for each conflict marker line in `data` (bytes or str; CRLF or LF)."""
    if isinstance(data, bytes):
        data = data.decode('utf-8', errors='replace')
    found, opened = [], False
    for n, line in enumerate(data.split('\n'), 1):
        line = line.rstrip('\r')
        m = MARKER.match(line)
        if m:
            kind = m.group(1)
            found.append('%s:%d: %s' % (name, n, {OPEN: 'a conflict\'s opening marker', BASE: 'a conflict\'s base marker',
                                                  CLOSE: 'a conflict\'s closing marker'}[kind]))
            opened = kind != CLOSE
        elif line == MIDDLE and opened:
            found.append('%s:%d: a conflict\'s middle marker' % (name, n))
    return found


class ConflictMarkers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = files()
        if cls.files is None:
            raise unittest.SkipTest('not a Git checkout')

    def test_no_conflict_is_committed(self):
        found = []
        for f in self.files:
            if f in ON_PURPOSE:
                continue
            data = text(f)
            if data is not None:
                found += markers(f, data)
        self.assertEqual(found, [], 'merge conflict markers left in (resolve the conflict, or list a document that '
                                    'shows them on purpose in ON_PURPOSE):\n' + '\n'.join(found[:60]))

    def test_the_check_sees_each_form(self):
        block = '\n'.join(['a', OPEN + ' HEAD', 'ours', MIDDLE, 'theirs', CLOSE + ' asset-library', 'b'])
        self.assertEqual(markers('f.md', block), ['f.md:2: a conflict\'s opening marker', 'f.md:4: a conflict\'s middle marker',
                                                  'f.md:6: a conflict\'s closing marker'])
        diff3 = '\r\n'.join([OPEN + ' ours', 'x', BASE + ' base', 'y', MIDDLE, 'z', CLOSE + ' theirs', ''])
        self.assertEqual([s.split(': ', 1)[1] for s in markers('g.py', diff3.encode())],
                         ['a conflict\'s opening marker', 'a conflict\'s base marker', 'a conflict\'s middle marker',
                          'a conflict\'s closing marker'])
        # (a half-resolved conflict: its closing marker alone is still found; a bare marker with nothing after it too)
        self.assertEqual(markers('h.js', 'x\n' + CLOSE + '\n'), ['h.js:2: a conflict\'s closing marker'])
        # what is not a marker: a heading's underline of = alone, a nested quote, more than seven, one inside a line
        plain = '\n'.join(['Title', MIDDLE, '> > quoted', '<' * 8 + ' eight', 'x = "%s y"' % OPEN, '  ' + CLOSE + ' indented'])
        self.assertEqual(markers('p.md', plain), [])

    def test_the_documents_on_purpose_are_there(self):
        present = set(self.files)
        self.assertEqual(sorted(ON_PURPOSE - present), [], 'ON_PURPOSE names a file Git does not have')
        for f in ON_PURPOSE:
            self.assertTrue(markers(f, (REPO / f).read_bytes()), '%s shows no conflict marker: take it out of ON_PURPOSE' % f)


if __name__ == '__main__':
    unittest.main()
