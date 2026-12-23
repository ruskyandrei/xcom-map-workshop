"""The skill's pages, the workspace's starter texts and the examples against the command they describe: every
`mapmaker ...` they show is a line the command's own parser takes, and every page a page links to is there."""
import ast
import contextlib
import html
import inspect
import io
import itertools
from pathlib import Path
import re
import sys
import textwrap
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE.parents[1]) not in sys.path:
    sys.path.insert(0, str(HERE.parents[1]))
import paths  # noqa: E402
paths.use('mapmaking')

import mapmaker  # noqa: E402

ROOT = HERE.parent
SKILLS = (ROOT / 'skill', ROOT / 'map-review')
TEXTS = sorted(itertools.chain(*(root.rglob('*.md') for root in SKILLS), (ROOT / 'templates').glob('*.md'),
                               (ROOT / 'examples').rglob('*.md')))
# the installed editor's own texts that show map maker commands: the agent's entry point at its top, and the
# getting-started page (its README)
INSTALLED = [ROOT.parent / 'release' / 'INSTALLED-AGENTS.md', ROOT.parent / 'release' / 'GETTING-STARTED.md']
SHOWN = re.compile(r'`(?:\.[\\/])?mapmaker(?:\.cmd)?((?:\s[^`]*)?)`')
NUMBERS = ('1', '2', '3')


def shown(text):
    """The command lines a text shows, each a list of words as written (a line may wrap inside its backticks)."""
    return [m.group(1).split() for m in SHOWN.finditer(text)]


def spellings(words):
    """The lines a shown command stands for: a word of alternatives (`top|sides`) is each of them, an optional part
    (`[w h levels]`) is there or not, a placeholder (`<key>`, `"<name>"`) is a word and `...` is nothing."""
    line = ' '.join(words)
    line = re.sub(r'"<[^>]*>"|<[^>]*>', 'WORD', line).replace('...', ' ')
    def inside(m):       # an optional part's own words are placeholders too (`[w h levels]`), its flags are flags
        return ' ' + ' '.join(w if w.startswith('-') or '|' in w else 'WORD' for w in m.group(1).split()) + ' '
    with_optional = re.sub(r'\[([^\]]*)\]', inside, line)
    without_optional = re.sub(r'\[[^\]]*\]', ' ', line)
    out = []
    for one in dict.fromkeys((with_optional, without_optional)):
        parts = [w.strip('.,;:') for w in re.findall(r'"[^"]*"|\S+', one)]     # a quoted name is one word
        parts = [w for w in parts if w]
        choices = [w.split('|') if '|' in w and not w.startswith('"') else [w] for w in parts]     # (a quoted word is one)
        out += [list(c) for c in itertools.product(*choices)]
    return out


def quoted_bars(words):
    """The quoted words of a shown line with a | inside: a | outside quotes shows alternatives (`top|sides`), but inside
    them it is one argument's own character, which no command reads as a choice (mapmaker library needs every word to
    match and has no alternatives), and a shell that takes the line apart may take it as a pipe."""
    return [w for w in re.findall(r'"[^"]*"', ' '.join(words)) if '|' in w]


def takes(parser, words, named_only=False):
    """Whether the parser takes the line: placeholders tried as words, then as numbers (a tile, a level, a size).
    `named_only`: the text only names the command (no arguments shown, or a line trailing off in `...`), so it is
    enough that the parser knows it and misses nothing but arguments."""
    for fill in ('thing', '1'):
        line = [fill if w == 'WORD' else w for w in words]
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            try:
                parser.parse_args(line)
                return True
            except SystemExit as stop:
                if stop.code == 0:      # --help
                    return True
        said = err.getvalue()
        if named_only and 'the following arguments are required' in said and 'invalid choice' not in said:
            return True
    return False


class Commands(unittest.TestCase):
    def test_there_are_texts(self):
        names = {p.name for p in TEXTS}
        self.assertLessEqual({'SKILL.md', 'AGENTS.md', 'README.md', 'checklist.md', 'published-projects.md'}, names)
        self.assertTrue(all(p.is_file() for p in INSTALLED))
        self.assertTrue(all(shown(p.read_text(encoding='utf-8')) for p in INSTALLED))

    def test_the_optional_skill_is_discoverable_from_launcher_help(self):
        parser = mapmaker.parser()
        for command in ([], ['init'], ['skill', 'update'], ['review']):
            with self.subTest(command=command):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as stop:
                    parser.parse_args(command + ['--help'])
                self.assertEqual(stop.exception.code, 0)
                self.assertIn('map-review', out.getvalue())

    maxDiff = None

    def test_every_shown_command_is_one_the_parser_takes(self):
        parser = mapmaker.parser()
        wrong = []
        for path in TEXTS + INSTALLED:
            for words in shown(path.read_text(encoding='utf-8')):
                for word in quoted_bars(words):
                    wrong.append('%s: mapmaker %s (a | inside quotes, %s: show one command for each)'
                                 % (path.relative_to(ROOT.parent).as_posix(), ' '.join(words), word))
                named_only = (words[-1:] == ['...'] or not any('<' in w for w in words)) and '--' not in ' '.join(words)
                for line in spellings(words):
                    if not line or line[0] == 'WORD':       # `mapmaker <command>`
                        continue
                    if not takes(parser, line, named_only):
                        wrong.append('%s: mapmaker %s' % (path.relative_to(ROOT.parent).as_posix(), ' '.join(line)))
        self.assertEqual(sorted(set(wrong)), [])

    def test_guide_examples_are_complete_mapmaker_commands(self):
        guide = (ROOT.parent / 'release/guide/guide.html').read_text(encoding='utf-8')
        chapter = guide.split('id="agent-maps"', 1)[1].split('<h2', 1)[0]
        parser = mapmaker.parser()
        checked = []
        for example in re.findall(r'<code>(.*?)</code>', chapter, re.S):
            for words in shown('`' + html.unescape(example) + '`'):
                if words:  # the launcher filename on its own is not a command
                    for line in spellings(words):
                        self.assertTrue(takes(parser, line), example)
                        checked.append(line[0])
        self.assertLessEqual({'init', 'doctor', 'open', 'server', 'skill', 'validate'}, set(checked))

    def test_the_spellings_of_a_shown_line(self):
        self.assertEqual(spellings(['shots', 'top|sides', '<key>']), [['shots', 'top', 'WORD'], ['shots', 'sides', 'WORD']])
        self.assertEqual(spellings(['new', '<map>', '"<name>"', '[w', 'h', 'levels]']),
                         [['new', 'WORD', 'WORD', 'WORD', 'WORD', 'WORD'], ['new', 'WORD', 'WORD']])
        self.assertEqual(spellings(['patch', '...']), [['patch']])
        self.assertEqual(spellings(['prefab', 'test', '"Freight', 'Car"', '--quick']),
                         [['prefab', 'test', '"Freight Car"', '--quick']])
        # a | inside quotes is no choice: the line is one, and it is refused
        self.assertEqual(spellings(['library', '"ladder|drainpipe"']), [['library', '"ladder|drainpipe"']])
        self.assertEqual(quoted_bars(['library', '"ladder|drainpipe"']), ['"ladder|drainpipe"'])
        self.assertEqual(quoted_bars(['shots', 'top|sides', '"Yard', 'Workshop"']), [])


# (a sample in a list item is indented with it: its fence and its lines alike)
SAMPLE = re.compile(r'<!-- api -->[ \t]*\n[ \t]*```\w*\n(.*?)```', re.S)


def sample_calls(code):
    """What a code sample asks of the generator's interface: (the object's name in the sample, the attribute, the
    keyword arguments of its call or None when it is not called)."""
    tree = ast.parse(textwrap.dedent(code))
    called = {id(n.func): [k.arg for k in n.keywords if k.arg] for n in ast.walk(tree) if isinstance(n, ast.Call)}
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
            out.append((n.value.id, n.attr, called.get(id(n))))
        elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Attribute) and isinstance(n.value.value, ast.Name) \
                and n.value.value.id == 'ctx':
            out.append(('ctx.' + n.value.attr, n.attr, called.get(id(n))))
    return out


class Samples(unittest.TestCase):
    """Every code sample marked `api` in the skill is Python that asks only for what the generator really has: the
    names `mapmaker api` lists (generator_api's listing: the document's, the prefab's, the sources' and the context's
    methods and values) with the keywords they take, and the shape tools' and ctx.rng's names."""

    def others(self):
        import random
        paths.use('shapes')
        import fit
        import land
        import make
        return {'ctx.rng': random.Random, 'land': land, 'make': make, 'fit': fit}

    def test_samples_ask_only_for_what_there_is(self):
        import generator_api
        listed = {}
        for row in generator_api.listing():
            listed.setdefault(row['owner'], {})[row['name']] = row
        reached = generator_api.sample_owners()
        classes = {e['owner']: generator_api.owner_class(e) for e in generator_api.OWNERS}
        others, wrong, seen = self.others(), [], 0
        for path in TEXTS:
            for m in SAMPLE.finditer(path.read_text(encoding='utf-8')):
                seen += 1
                for owner, name, keywords in sample_calls(m.group(1)):
                    if owner in reached:
                        row = listed[reached[owner]].get(name)
                        if row is None:
                            wrong.append('%s: %s.%s (not in mapmaker api)' % (path.name, owner, name))
                            continue
                        thing = getattr(classes[reached[owner]], name) if row['kind'] == 'method' else None
                    elif owner in others:
                        thing = getattr(others[owner], name, None)
                        if thing is None:
                            wrong.append('%s: %s.%s' % (path.name, owner, name))
                            continue
                    else:
                        continue            # a value of the sample's own (a result, a list)
                    if keywords and callable(thing):
                        takes_these = inspect.signature(thing).parameters
                        if not any(p.kind == p.VAR_KEYWORD for p in takes_these.values()):
                            wrong += ['%s: %s.%s(%s=)' % (path.name, owner, name, k) for k in keywords if k not in takes_these]
        self.assertEqual(wrong, [])
        self.assertGreater(seen, 8)         # (those indented in a list item among them)


# (a generator's call named in a text of the map maker's own code, an advice or a docstring: `d.model(..., hides=True)`)
CALLED = re.compile(r'\b(ctx\.doc|ctx|d|p)\.([a-z_]\w*)\(')
PLACEHOLDER = re.compile(r'%[-#0 +]*\d*(?:\.\d+)?[rsdgf]|<[^<>]*>')


def named_calls(text):
    """The generator calls a text names, each as a Python call (a format's place and a <placeholder> made a name)."""
    out = []
    for m in CALLED.finditer(text):
        depth, k = 0, m.end() - 1
        while k < len(text):
            depth += {'(': 1, ')': -1}.get(text[k], 0)
            if depth == 0:
                break
            k += 1
        out.append(PLACEHOLDER.sub('_', text[m.start():k + 1]))
    return out


class AdviceTexts(unittest.TestCase):
    """Every generator call the map maker's own modules name in their words (a check's advice, a compile's, a
    docstring) asks only for keywords the call takes, as the skill's samples are held (F-982: check build advised
    a model extra=, which d.model does not take). A name the interface does not have is some other script's (the
    pictures' canvas), and is passed over."""

    def test_named_calls_take_their_keywords(self):
        import generator_api
        listed = {}
        for row in generator_api.listing():
            listed.setdefault(row['owner'], {})[row['name']] = row
        reached = generator_api.sample_owners()
        classes = {e['owner']: generator_api.owner_class(e) for e in generator_api.OWNERS}
        wrong, held = [], 0
        for path in sorted(ROOT.glob('*.py')):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
                    continue
                for text in named_calls(node.value):
                    try:
                        call = ast.parse(text, mode='eval').body
                    except SyntaxError:
                        wrong.append('%s:%d: %s (not a call)' % (path.name, node.lineno, text))
                        continue
                    owner = reached.get(ast.unparse(call.func.value))
                    row = listed.get(owner, {}).get(call.func.attr)
                    if row is None or row['kind'] != 'method':
                        continue
                    params = inspect.signature(getattr(classes[owner], call.func.attr)).parameters
                    if any(p.kind == p.VAR_KEYWORD for p in params.values()):
                        continue
                    held += 1
                    wrong += ['%s:%d: %s (%s=)' % (path.name, node.lineno, text, k.arg) for k in call.keywords
                              if k.arg and k.arg not in params]
        self.assertEqual(wrong, [])
        self.assertGreater(held, 8)

    def test_a_wrong_keyword_is_found(self):
        self.assertEqual(named_calls("in a generator: d.model(..., extra={'hidesWithFloor': True}) or p.model(%r)"),
                         ["d.model(..., extra={'hidesWithFloor': True})", 'p.model(_)'])


# (a change list shown in a text: mapmaker patch apply's own parser takes it)
CHANGES = re.compile(r'<!-- changes -->[ \t]*\n[ \t]*```\w*\n(.*?)```', re.S)


class ChangeListSamples(unittest.TestCase):
    """Every change list a text shows (marked `changes`) is one `mapmaker patch apply` takes: its form, each
    operation and each field, read by the command's own parser (change_lists.parse)."""

    def test_samples_are_lists_the_command_takes(self):
        import json
        import change_lists
        from patch_ops import PatchError
        wrong, seen = [], 0
        for path in TEXTS:
            for m in CHANGES.finditer(path.read_text(encoding='utf-8')):
                seen += 1
                try:
                    parsed = change_lists.parse(json.loads(m.group(1)))
                except (ValueError, PatchError) as error:
                    wrong.append('%s: %s' % (path.name, error))
                    continue
                if not parsed.changes:
                    wrong.append('%s: an empty list' % path.name)
        self.assertEqual(wrong, [])
        self.assertGreaterEqual(seen, 1)

    def test_the_examples_change_lists_are_lists_the_command_takes(self):
        """A change list an example ships as a file (a JSON file under examples whose format is mapmaker-changes)."""
        import json
        import change_lists
        from patch_ops import PatchError
        wrong, seen = [], 0
        for path in sorted((ROOT / 'examples').rglob('*.json')):
            value = json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(value, dict) or value.get('format') != change_lists.FORMAT:
                continue
            seen += 1
            try:
                if not change_lists.parse(value).changes:
                    wrong.append('%s: an empty list' % path.name)
            except (ValueError, PatchError) as error:
                wrong.append('%s: %s' % (path.name, error))
        self.assertEqual(wrong, [])
        self.assertGreaterEqual(seen, 1)


CONTRACTS = ROOT.parents[1] / 'research' / 'editor-contracts.md'
LISTED = r'((?:`[^`]+`(?:,\s*|\s+and\s+)?)+)'
# where the workspace's instructions, the skill and the editor contracts say which commands reach the user's editor
TALK = (re.compile(r'Only ' + LISTED + r'\s*talk to'), re.compile(r'talk to the user\'s editor are ' + LISTED))
READ = re.compile(r'Of those, ' + LISTED + r'\s*only read there')


def editor_commands():
    """{the words of each command that takes --editor: whether it also takes --apply (may write)}, from the parser."""
    import argparse
    out = {}

    def walk(parser, words):
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction):
                for name, sub in action.choices.items():
                    walk(sub, words + [name])
        options = {o for a in parser._actions for o in a.option_strings}
        if words and '--editor' in options:
            out[' '.join(words)] = '--apply' in options
    walk(mapmaker.parser(), [])
    return out


def named_in(pattern, text):
    """The commands a text's sentence of that pattern names, each as its words without --editor; None without one."""
    found = pattern.search(' '.join(text.split()))
    if found is None: return None
    return sorted(c.replace(' --editor', '') for c in re.findall(r'`([^`]+)`', found.group(1)))


class EditorReach(unittest.TestCase):
    """The commands that talk to the user's editor, and those of them that only read there, are said alike in the
    workspace's instructions, the skill and the editor contracts, and are the parser's commands that take --editor (and
    of them those that take no --apply)."""

    def test_the_texts_name_the_commands_that_reach_the_users_editor(self):
        commands = editor_commands()
        self.assertLessEqual({'fetch', 'projects', 'put', 'prefab fetch', 'prefab list', 'prefab import'}, set(commands))
        reading = sorted(c for c, writes in commands.items() if not writes)
        for path in (ROOT / 'skill' / 'SKILL.md', ROOT / 'templates' / 'AGENTS.md', CONTRACTS):
            text = path.read_text(encoding='utf-8')
            talk = next((n for n in (named_in(p, text) for p in TALK) if n is not None), None)
            self.assertEqual(talk, sorted(commands), path.name)
            self.assertEqual(named_in(READ, text), reading, path.name)


class Pages(unittest.TestCase):
    def test_the_two_agent_files_say_the_same(self):
        self.assertEqual((ROOT / 'templates' / 'CLAUDE.md').read_text(encoding='utf-8').strip(), '@AGENTS.md')

    def test_texts_are_plain(self):
        for path in TEXTS:
            data = path.read_bytes()
            self.assertNotIn(b'\r', data, path.name)
            self.assertEqual([c for c in data.decode('utf-8') if ord(c) > 127], [], path.name)

    def test_the_skill_names_every_reference(self):
        for root in SKILLS:
            skill = (root / 'SKILL.md').read_text(encoding='utf-8')
            for page in sorted((root / 'references').glob('*.md')):
                self.assertIn('references/%s' % page.name, skill, page.name)

    def test_review_is_a_separate_offer_at_handoff(self):
        making, review = ((root / 'SKILL.md').read_text(encoding='utf-8') for root in SKILLS)
        link = '../map-review/SKILL.md'
        before, report = making.split('## The report', 1)
        self.assertNotIn(link, before)
        self.assertEqual(report.count(link), 1)
        self.assertTrue(review.startswith('---\nname: map-review\n'))
        self.assertIn('Report findings by default', review)
        self.assertIn('$map-review', (SKILLS[1] / 'agents/openai.yaml').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
