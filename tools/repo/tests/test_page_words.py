"""Words the editor's page never shows: what is shipped is usable, so no text of the page says a thing is untried,
waits for its game test or is not built yet (16 November 2026). The page's scripts and its index.html are read with
their comments taken out (a comment may say what the code avoids), and no shown text may hold one of WORDS."""
from pathlib import Path
import re
import unittest

WEB = Path(__file__).resolve().parents[2] / 'viewer' / 'web'
WORDS = ('not built yet', 'game test passes', 'untried', 'not verified in game', 'not been tried')
BLOCK, LINE, HTML = re.compile(r'/\*.*?\*/', re.S), re.compile(r'(?<![:\'"\\])//[^\n]*'), re.compile(r'<!--.*?-->', re.S)


def shown(path):
    """The file's text without its comments (a script's /* */ and // ones, a page's <!-- -->)."""
    text = path.read_text(encoding='utf-8')
    return HTML.sub('', text) if path.suffix == '.html' else LINE.sub('', BLOCK.sub('', text))


class PageWords(unittest.TestCase):
    def test_the_page_never_says_a_thing_is_untried(self):
        files = sorted(WEB.glob('*.js')) + [WEB / 'index.html']
        self.assertGreater(len(files), 50)
        found = [f'{f.name}: "{w}"' for f in files for w in WORDS if w in shown(f).lower()]
        self.assertEqual(found, [], 'text the page shows says a thing is untried or not built yet')

    def test_comments_are_left_out_and_shown_text_is_not(self):
        self.assertEqual(LINE.sub('', BLOCK.sub('', "a = 1; // untried\n/* not built yet */ b = 'x';")).strip(), "a = 1; \n b = 'x';")
        self.assertIn('untried', LINE.sub('', BLOCK.sub('', "say('it is untried');")))
        self.assertIn('https://example', LINE.sub('', "const u = 'https://example';"))


if __name__ == '__main__':
    unittest.main()
