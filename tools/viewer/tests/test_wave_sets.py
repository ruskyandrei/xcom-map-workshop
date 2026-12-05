"""A wave set in words (missions.py wave_set_words; the EXALT missions plan, D-2): the cases web/missions.js
waveSetWords passes too (wave_set_cases.json)."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import missions  # noqa: E402


class WaveSetWords(unittest.TestCase):
    def test_the_shared_cases(self):
        for case in json.loads((HERE / 'wave_set_cases.json').read_text(encoding='utf-8'))['cases']:
            self.assertEqual(missions.wave_set_words(case['event']), case['words'], case)


if __name__ == '__main__':
    unittest.main()
