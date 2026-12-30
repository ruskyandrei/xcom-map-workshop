"""In-place readback on a temporary copy of the original base if available."""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import base_cues  # noqa: E402
import stream_copy  # noqa: E402
from package import Package  # noqa: E402

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402

BASE, WHY = labpaths.test_file('XCOM_ALIENBASE01_UPK', labpaths.lwr_cooked('AlienBase01.upk'), 'AlienBase01.upk')


@unittest.skipUnless(BASE and BASE.is_file(), WHY)
class BaseCues(unittest.TestCase):
    def test_three_allowlisted_classes_keep_turn_bounds_export_and_graph(self):
        sha = hashlib.sha256(BASE.read_bytes()).hexdigest()
        p = Package(BASE)
        original, unread = base_cues.inventory(p, sha)
        self.assertFalse(unread)
        chosen = [next(o for o in original.values() if o['actorClass'] == cls and not o['blocked'])
                  for cls in base_cues.CLASSES]
        moves = [dict(o, location=[o['location'][0] + 2.5, o['location'][1] - 41, o['location'][2] + 9]) for o in chosen]
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / 'Moved.upk'
            rows, wanted = base_cues.apply(BASE, BASE, dest, sha, moves)
            self.assertEqual(len(rows), 3)
            q = Package(dest)
            self.assertEqual(stream_copy.native_copy.level_actors(q), stream_copy.native_copy.level_actors(p))
            self.assertEqual(len(q.exports), len(p.exports))
            base_cues.check(q, dict(original, **wanted), sha)
            with self.assertRaises(ValueError):
                base_cues.expect([dict(moves[0], rotation=[0, 88, 0])], original)
            with self.assertRaises(ValueError):
                base_cues.expect([dict(moves[0], export=0)], original)
        self.assertEqual(hashlib.sha256(BASE.read_bytes()).hexdigest(), sha)
