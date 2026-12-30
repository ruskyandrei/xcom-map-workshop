"""The base cue override is a separate translation, never a piece copy or a stream edit."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import compiler  # noqa: E402
import base_cues  # noqa: E402
from editor_fixtures import codes, document, scene  # noqa: E402


def override():
    source = document()['source']
    cue = dict(actor='PointInSpace_7', actorClass='PointInSpace', export=61,
               sha256=source['sha256'], rotation=[0, 123, 0])
    return base_cues.cue_record(cue, [0.02, 2.5, 30], source)


class CueCompiler(unittest.TestCase):
    def test_move_passes_through_without_adding_a_piece(self):
        doc = document([override()])
        spec, report = compiler.compile_project(doc, scene())
        self.assertEqual(codes(report), [], report)
        patch, native = compiler.native_split(spec)
        self.assertFalse(native['copies'])
        self.assertNotIn('baseCues', patch)
        self.assertEqual(native['baseCues'], [base_cues.wish(override(), doc['source'])])
        self.assertNotIn('streamMoves', native)

    def test_cleared_trigger_duplicate_index_and_extra_edit_are_errors(self):
        one = override()
        for doc in [document([one], cleared=True), document([one, one]),
                    document([dict(one, sizeBy=[1, 2, 3])]),
                    document([dict(one, target=dict(one['target'], level='stream'))]),
                    document([dict(one, cue=dict(one['cue'], sha256='3' * 64))])]:
            with self.subTest(doc=doc):
                _, report = compiler.compile_project(doc, scene())
                self.assertIn('base-cue', codes(report), report)
