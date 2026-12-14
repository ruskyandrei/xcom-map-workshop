"""What a mapmaker command answers, and how it ends (the agent map making plan, section 4).

Every command gives one `Result`: its status, what it was about, what it found, where the evidence is and what to do
next when it did not succeed. `mapmaker.py` prints it, short and readable by default and as one versioned JSON object
with `--json`, and ends the process with the status's number:

    0  ok            the command did what it was asked; warnings, things to judge and skips are listed apart
    1  failed        a check found an error, or the work could not be done
    2  usage         the command line was wrong (argparse's own number)
    3  conflict      something changed under the command (a revision moved, a name is taken, a job is running)
    4  unavailable   a prerequisite is missing (no game, no browser, no server, a map not prepared)

A finding has a level:
    error    a definite fault: the command fails
    warning  a thing the game may show or play wrong; the command still succeeds
    judge    a thing only a look can decide (a tight gap, a view), listed for review
    skipped  a check that did not run, with why: it never counts as a pass
    note     what was done or chosen

A command that cannot do its work raises `Stop` with the status and what to do next, so a tool that failed to run
never ends as a clean check.
"""
import json

FORMAT = 1
OK, FAILED, USAGE, CONFLICT, UNAVAILABLE = 'ok', 'failed', 'usage', 'conflict', 'unavailable'
EXIT = {OK: 0, FAILED: 1, USAGE: 2, CONFLICT: 3, UNAVAILABLE: 4}
LEVELS = ('error', 'warning', 'judge', 'skipped', 'note')
HEADINGS = {'error': 'Errors', 'warning': 'Warnings', 'judge': 'To judge by eye', 'skipped': 'Skipped', 'note': 'Notes'}


class Stop(Exception):
    """A command that ends without doing its work: `status` (FAILED, USAGE, CONFLICT or UNAVAILABLE), why, and what
    to do next. `data` goes into the result as it is."""

    def __init__(self, status, message, next=None, code=None, **data):
        super().__init__(message)
        if status not in EXIT or status == OK:
            raise ValueError('a stop needs a status other than ok, not %r' % (status,))
        self.status, self.message, self.next, self.code, self.data = status, message, next, code, data


class Result:
    def __init__(self, command, target=None):
        self.command, self.target = command, target
        self.status = None              # set by `stop`; else worked out from the findings
        self.revision = self.run = self.next = None
        self.summary = None             # one line saying what happened
        self.findings, self.evidence, self.data = [], [], {}

    # ---- findings -------------------------------------------------------------------------------------------------
    def find(self, level, code, message, where=None, **more):
        if level not in LEVELS:
            raise ValueError('no finding level %r' % (level,))
        finding = dict(level=level, code=code, message=message)
        if where is not None: finding['where'] = where
        finding.update(more)
        self.findings.append(finding)
        return finding

    def error(self, code, message, where=None, **more): return self.find('error', code, message, where, **more)
    def warn(self, code, message, where=None, **more): return self.find('warning', code, message, where, **more)
    def judge(self, code, message, where=None, **more): return self.find('judge', code, message, where, **more)
    def skip(self, code, message, where=None, **more): return self.find('skipped', code, message, where, **more)
    def note(self, code, message, where=None, **more): return self.find('note', code, message, where, **more)

    def keep(self, path, what):
        """A file the command wrote or read as evidence (a report, a picture, a snapshot)."""
        self.evidence.append(dict(path=str(path), what=what))
        return path

    def stop(self, status, message, next=None, code=None):
        """The command ended without doing its work (a `Stop` caught by mapmaker.py)."""
        self.status, self.summary, self.next = status, message, next
        if code: self.data.setdefault('code', code)
        return self

    def merge(self, other, where=None):
        """Another result's findings and evidence taken into this one (a command made of several checks)."""
        for finding in other.findings:
            self.findings.append(dict(finding, **({'where': where} if where and 'where' not in finding else {})))
        self.evidence.extend(other.evidence)
        if other.status and other.status != OK and not self.status:
            self.status, self.next = other.status, self.next or other.next
        return self

    # ---- the answer -----------------------------------------------------------------------------------------------
    def count(self, level):
        return sum(1 for f in self.findings if f['level'] == level)

    def outcome(self):
        if self.status: return self.status
        return FAILED if self.count('error') else OK

    def exit_code(self):
        return EXIT[self.outcome()]

    def as_dict(self):
        out = dict(mapmaker=FORMAT, command=self.command, status=self.outcome())
        for key in ('target', 'revision', 'run', 'summary'):
            if getattr(self, key) is not None: out[key] = getattr(self, key)
        out['counts'] = {level: self.count(level) for level in LEVELS if self.count(level)}
        out['findings'] = self.findings
        out['evidence'] = self.evidence
        if self.data: out['data'] = self.data
        if self.next: out['next'] = self.next
        return out

    def as_json(self):
        return json.dumps(self.as_dict(), ensure_ascii=False)

    def lines(self, limit=12):
        """The short answer: the status line, each level's findings under its heading (the first `limit` of a code,
        then how many more), the evidence and the next step."""
        status = self.outcome()
        head = '%s: %s' % (self.command, status.upper() if status != OK else 'ok')
        if self.target is not None: head += ' (%s)' % self.target
        if self.revision is not None: head += ', revision %s' % self.revision
        if self.run is not None: head += ', run %s' % self.run
        out = [head]
        if self.summary: out.append(self.summary)
        for level in LEVELS:
            found = [f for f in self.findings if f['level'] == level]
            if not found: continue
            out.append('%s (%d):' % (HEADINGS[level], len(found)))
            seen = {}
            for f in found:
                seen[f['code']] = seen.get(f['code'], 0) + 1
                if seen[f['code']] <= limit:
                    out.append('  [%s] %s%s' % (f['code'], f['message'], ' @ %s' % (f['where'],) if f.get('where') is not None else ''))
            for code, n in seen.items():
                if n > limit: out.append('  [%s] ... and %d more (--json lists them all)' % (code, n - limit))
        for e in self.evidence:
            out.append('%s: %s' % (e['what'], e['path']))
        if self.next: out.append('Next: %s' % self.next)
        return out


def progress(text):
    """A line of progress, on the error stream: the answer alone goes to standard output."""
    import sys
    sys.stderr.write(str(text).rstrip() + '\n')
    sys.stderr.flush()
