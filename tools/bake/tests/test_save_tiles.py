"""Reading tactical flags and outgoing links with tools/lab/save_tiles.py on synthetic saves."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'lab'))
sys.path.insert(0, str(HERE.parents[1] / 'upk'))
import save_tiles  # noqa: E402
import package_edit  # noqa: E402
import world_links  # noqa: E402


def store(flags, dims=(3, 3, 2)):
    """A static store of one chunk (3 x 3 x 2 tiles) with the 18 flag words `flags`, as the game saves it."""
    out = struct.pack('<II', 1, 1) + struct.pack('<I', 0) + struct.pack('<3i', *dims)
    out += struct.pack('<IIiiiI', 0, 18, 0, 0, 0, 18)
    return out + b''.join(struct.pack('<IB', f, 1) for f in flags)


def chunk(payload, block=40):
    """A compressed chunk of the game's: the payload in blocks of `block` bytes, each one LZO1X literal run."""
    parts = [payload[i:i + block] for i in range(0, len(payload), block)]
    packed = [package_edit.lzo_literals(part) for part in parts]
    head = struct.pack('<4I', save_tiles.TAG, block, sum(len(c) for c in packed), len(payload))
    return head + b''.join(struct.pack('<2I', len(c), len(part)) for c, part in zip(packed, parts)) + b''.join(packed)


def save_floor_data():
    """A reciprocal climb and a drop to a different tile. Save references have two words."""
    def step(to, kind, obj):
        return (struct.pack('<iiifiiI', *to, 1., *obj, 2) + bytes([kind, 7])
                + struct.pack('<I6f', 2, 1., 2., 3., 4., 5., 6.))

    def floor(*steps):
        return (struct.pack('<6fI', 48., 48., 0., 0., 0., 1., len(steps)) + b''.join(steps)
                + struct.pack('<B4i', 0, 89, 88, -1, -1))

    ladder = (21, 20)
    tiles = {0: floor(step((1, 0, 1), 4, ladder)), 1: floor(),
             10: floor(step((0, 0, 0), 4, ladder), step((1, 0, 0), 5, (-1, -1)))}
    head = struct.pack('<6i', 1, 1, 0, 3, 3, 2)
    body = struct.pack('<6I', 0, len(tiles), 0, 0, 0, 18)
    body += b''.join(tiles.get(i, floor()) + bytes([i in tiles]) for i in range(18))
    empty = struct.pack('<5i', 1, 0, 3, 3, 2)
    return store([0] * 18) + empty + head + body + empty


class SaveTiles(unittest.TestCase):
    def test_the_store_is_found_in_a_decompressed_save_and_compared_with_the_baked_one(self):
        baked_flags = [0x020000] * 18
        saved_flags = list(baked_flags)
        saved_flags[0] = 0x622820       # tile (0, 0, 0): a floor after the rebuild
        saved_flags[4] = 0x0A8040       # tile (1, 1, 0): occupied
        # the dims alone, before the store, are not taken for it (a save names them elsewhere too)
        first = b'x' * 61 + struct.pack('<3i', 3, 3, 2) + b'y' * 30
        payload = first + store(saved_flags) + b'z' * 77
        data = bytes(save_tiles.HEADER) + chunk(payload[:100]) + chunk(payload[100:], block=64)
        blob = save_tiles.decompress(data)
        self.assertEqual(blob, payload)
        saved = save_tiles.static_store(blob, (3, 3, 2), 1)
        baked = save_tiles.wdparse.parse(store(baked_flags), 0)
        self.assertEqual(save_tiles.flags(saved, 0, 0, 0), 0x622820)
        self.assertEqual(save_tiles.flags(saved, 1, 1, 0), 0x0A8040)
        self.assertEqual(save_tiles.flags(saved, 2, 2, 1), 0x020000)
        self.assertIsNone(save_tiles.flags(saved, 3, 0, 0))
        lines, counts = save_tiles.rows(baked, saved, 0, 2, 0, 1, 0)
        self.assertEqual(counts, (0, 1, 2))
        self.assertEqual(lines[1], '  y   0: 020000..->622820F.* 020000..->020000..  020000..->020000.. ')
        self.assertIn('020000..->0a8040.O*', lines[0])
        with self.assertRaises(ValueError):
            save_tiles.static_store(blob, (52, 39, 12), 1404)
        with self.assertRaises(ValueError):
            save_tiles.decompress(bytes(save_tiles.HEADER) + b'not a save')

    def test_saved_links_are_directional_and_keep_the_save_reference(self):
        payload = save_floor_data()
        data = bytes(save_tiles.HEADER) + chunk(payload)
        baked = save_tiles.wdparse.parse(payload, 0)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'save1'
            path.write_bytes(data)
            output = StringIO()
            with mock.patch.object(save_tiles, 'baked_store', return_value=(baked, None)), redirect_stdout(output):
                result = save_tiles.main([str(path), 'Map.upk', '--links', '0', '0', '0', '--links', '1', '0', '1',
                                          '--links', '1', '0', '0', '--links', '2', '0', '0', '--tiles', '0', '0', '0', '0', '0'])
            self.assertEqual(result, 0)
            self.assertEqual(path.read_bytes(), data)
            err = StringIO()
            with mock.patch.object(save_tiles, 'baked_store', return_value=(baked, None)), redirect_stderr(err), self.assertRaises(SystemExit):
                save_tiles.main([str(path), 'Map.upk', '--links', '3', '0', '0'])
            self.assertIn('outside the grid', err.getvalue())
        text = output.getvalue()
        self.assertIn('(0, 0, 0) -> (1, 0, 1) ClimbLadder Landing', text)
        self.assertIn('(1, 0, 1) -> (0, 0, 0) ClimbLadder Landing', text)
        self.assertIn('(1, 0, 1) -> (1, 0, 0) DropDown Landing', text)
        self.assertEqual(text.count('ref=(21, 20)'), 2)
        self.assertIn('(4.0, 5.0, 6.0)', text)
        self.assertIn('(1, 0, 0) no outgoing links', text)
        self.assertIn('(2, 0, 0) no floor record', text)
        self.assertIn('tiles x 0..0', text)

    def test_links_require_the_complete_store_and_matching_dimensions(self):
        blob = save_floor_data()
        static = save_tiles.wdparse.parse(blob, 0)
        floor = save_tiles.saved_floors(blob, static)[(1, 0, 1)]
        self.assertEqual((floor['actor'], floor['volume']), ((89, 88), (-1, -1)))
        for damaged in (blob[:-1], blob[:-84], blob[:-12] + struct.pack('<3i', 2, 3, 2)):
            with self.subTest(size=len(damaged)), self.assertRaises(ValueError):
                save_tiles.saved_floors(damaged, static)

    def test_package_floor_reference_layout_stays_single_word(self):
        rec = dict(loc=(0, 0, 0), normal=(0, 0, 1), ramp=0, actor=34, volume=56,
                   links=[dict(to=(1, 0, 1), cost=1., obj=78, types=[4, 7], pos=[])])
        raw = world_links.encode_floor(rec)
        decoded, end = world_links.parse_element('floor', raw, 0)
        self.assertEqual((decoded['actor'], decoded['volume'], decoded['links'][0]['obj']), (34, 56, 78))
        self.assertEqual(end, len(raw))
        self.assertEqual(world_links.encode_floor(decoded), raw)


if __name__ == '__main__':
    unittest.main()
