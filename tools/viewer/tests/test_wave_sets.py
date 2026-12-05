"""A wave set in words (missions.py wave_set_words; the EXALT missions plan, D-2) and as a stage (stage_words; the
EXALT stages plan, B3): the cases web/missions.js waveSetWords and stageWords pass too (wave_set_cases.json)."""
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

    def test_the_shared_stage_cases(self):
        stages = json.loads((HERE / 'wave_set_cases.json').read_text(encoding='utf-8'))['stages']
        self.assertGreaterEqual(len(stages), 6)
        for case in stages:
            self.assertEqual(missions.stage_words(dict(event=case['event'], disable=case['disable'])), case['words'], case)

    def test_a_covert_extractions_waves(self):
        waves = json.loads((HERE / 'wave_set_cases.json').read_text(encoding='utf-8'))['waves']
        self.assertEqual([missions.stage_words(s, waves['sets']) for s in waves['sets']], waves['words'])
        self.assertEqual(sorted(waves['sets'], key=lambda s: missions.stage_wave(s, waves['sets']))[0]['set'], waves['order'][0])


if __name__ == '__main__':
    unittest.main()
