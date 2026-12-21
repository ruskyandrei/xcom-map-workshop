"""lzo1x.compress (the compressed builds plan, stage S1; F-266): its streams decode to the block, in the forms the LZO
library's own compressors write."""
from pathlib import Path
import random
import sys
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import decomp  # noqa: E402
import lzo1x  # noqa: E402
from package_edit import lzo_literals  # noqa: E402
import upkinfo  # noqa: E402
from upk_fixtures import made_up_package  # noqa: E402

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402

# URB_Bar as shipped: XCOM_BAR_UPK, else the LWR install's (tools/viewer/settings.py); without it that test skips
BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
BLOCK = 1 << 17


def walk(stream):
    """The instructions of an LZO1X stream, read as the decoder reads them: [(kind, where it starts in the output,
    length, distance)] with kind 'literal', 'M2', 'M3', 'M4' or 'end'. Fails (AssertionError) on any form the
    compressor must not write: a two- or three-byte special match after a literal run or a match's trailing literals,
    or bytes after the end marker."""
    ops, ip, op, state = [], 0, 0, 0

    def extended(base):
        nonlocal ip
        n = 0
        while stream[ip] == 0:
            n += 255
            ip += 1
        n += base + stream[ip]
        ip += 1
        return n
    t = stream[0]
    if t > 17:
        ip, n = 1, t - 17
        ops.append(('literal', op, n, 0))
        ip, op = ip + n, op + n
        state = 4 if n >= 4 else n
    while True:
        t = stream[ip]
        ip += 1
        if t < 16:
            assert state == 0, 'a special match (instruction %d after state %d) at %d' % (t, state, ip - 1)
            n = (extended(15) if t == 0 else t) + 3
            ops.append(('literal', op, n, 0))
            ip, op = ip + n, op + n
            state = 4
            continue
        if t >= 64:
            dist = ((t >> 2) & 7) + (stream[ip] << 3) + 1
            ip += 1
            kind, length, s = 'M2', (t >> 5) + 1, t & 3
        elif t >= 32:
            length = (t & 31 or extended(31)) + 2
            v = stream[ip] | stream[ip + 1] << 8
            ip += 2
            kind, dist, s = 'M3', (v >> 2) + 1, v & 3
        else:
            length = (t & 7 or extended(7)) + 2
            v = stream[ip] | stream[ip + 1] << 8
            ip += 2
            dist = ((t & 8) << 11) + (v >> 2)
            if dist == 0:
                ops.append(('end', op, 0, 0))
                assert ip == len(stream), 'bytes after the end marker'
                return ops
            kind, dist, s = 'M4', dist + 16384, v & 3
        ops.append((kind, op, length, dist))
        op += length
        if s:
            ops.append(('literal', op, s, 0))
            ip, op = ip + s, op + s
        state = s


def planted(dist, length, seed=1):
    """A block whose one long repeat is `length` bytes at `dist` back, starting at the repeat's own start: one byte,
    the random run, zeros up to the copy (a match that ends where the copy starts, so the copy is looked at from its
    first byte), the copy, then random bytes that differ from what follows the first."""
    rng = random.Random(seed)
    run = bytes(rng.randrange(1, 256) for _ in range(length))
    gap = dist - length
    assert gap >= 40        # room for the zeros' own match at the skip-ahead's step after the run
    tail = bytes(rng.randrange(1, 256) for _ in range(40))
    return b'\x5a' + run + bytes(gap) + run + tail, 1 + dist


def matches(ops):
    return [o for o in ops if o[0] in ('M2', 'M3', 'M4')]


class CompactSearch(unittest.TestCase):
    def test_determinism_tail_and_ordinary_three_byte_matches(self):
        rng = random.Random(118)
        for size in (1, 3, 4, 13, 14, 16, 17, 18, 33, 238, 239, 289, 2048, 16384, 49151, BLOCK):
            for data in (rng.randbytes(size), bytes(size), bytes(rng.randrange(7) for _ in range(size))):
                result = lzo1x.compress_compact(data)
                self.assertEqual(result, lzo1x.compress_compact(data))
                self.assertEqual(lzo1x.decompress(result, size), data)
                ops = walk(result)
                self.assertEqual(ops[-2][0], 'literal')
                self.assertGreaterEqual(ops[-2][2], min(13, size))
                self.assertEqual(ops[-1][0], 'end')
        for distance in (2047, 2048, 2049, 16383, 16384, 16385, 49151, 49152):
            for length in (3, 4, 8, 9, 34, 300):
                text, _ = planted(distance, length)
                result = lzo1x.compress_compact(text)
                self.assertEqual(lzo1x.decompress(result), text)
                for op, _, n, d in walk(result):
                    if op.startswith('M') and n == 3:
                        self.assertEqual(op, 'M2')
                        self.assertLessEqual(d, 2048)
        self.assertIn(('M2', 4, 3, 4), walk(lzo1x.compress_compact(b'abcdabce' + bytes(13))))
        with self.assertRaises(ValueError):
            lzo1x.compress_compact(b'')


class Expansion(unittest.TestCase):
    def test_expansion_stops_before_writing_past_the_block(self):
        class Guarded(bytearray):
            def __iadd__(self, part):
                if len(self) + len(part) > 7:
                    raise AssertionError('wrote beyond the declared block')
                return super().__iadd__(part)

        # Four literals then a repeat at distance one. One extension byte can add 255 bytes.
        start = bytes([21]) + b'abcd'
        end = b'\x11\0\0'
        long_match = start + bytes([32, 0, 1, 0, 0]) + end
        self.assertEqual(len(lzo1x.decompress(long_match)), 293)
        cases = {'short match': start + bytes([96, 0]) + end, 'long match': long_match,
                 'trailing literal': start + bytes([65, 0]) + b'x' + end,
                 'initial literals': bytes([25]) + b'abcdefgh' + end,
                 'literal run': bytes([5]) + b'abcdefgh' + end}
        with mock.patch.object(lzo1x, 'bytearray', Guarded, create=True):
            for name, data in cases.items():
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'not 7'):
                    lzo1x.decompress(data, 7)


class RoundTrips(unittest.TestCase):
    def check(self, data, msg=None):
        stream = lzo1x.compress(data)
        self.assertEqual(lzo1x.decompress(stream, len(data)), data, msg)
        ops = walk(stream)
        self.assertEqual(sum(o[2] for o in ops), len(data), msg)
        return stream, ops

    def test_an_empty_block_is_refused(self):
        with self.assertRaises(ValueError):
            lzo1x.compress(b'')

    def test_every_length_to_300(self):
        rng = random.Random(3)
        for n in range(1, 301):
            self.check(bytes(rng.randrange(256) for _ in range(n)), n)
            self.check(bytes(n), n)
            self.check(bytes(rng.randrange(4) for _ in range(n)), n)

    def test_zeroes_and_one_byte_repeated(self):
        for n in (14, 15, 100, 4096, BLOCK):
            stream, ops = self.check(bytes(n), n)
            self.check(b'\xab' * n, n)
            if n >= 100:
                self.assertLess(len(stream), 40 + n // 200, n)

    def test_repeating_patterns_of_each_period(self):
        rng = random.Random(5)
        for period in range(1, 21):
            unit = bytes(rng.randrange(256) for _ in range(period))
            data = (unit * (5000 // period + 1))[:5000]
            stream, ops = self.check(data, period)
            self.assertLess(len(stream), 100, period)

    def test_random_bytes_stay_within_a_few_bytes_of_literal(self):
        rng = random.Random(11)
        for n in (300, 5000, BLOCK):
            data = rng.randbytes(n)
            stream, _ = self.check(data, n)
            self.assertLessEqual(len(stream), len(lzo_literals(data)) + 16, n)

    def test_planted_repeats_at_each_distance(self):
        # each form's farthest distance and the next; 49,152 is past what LZO1X can say
        for dist, form in ((2048, 'M2'), (2049, 'M3'), (16384, 'M3'), (16385, 'M4'), (49151, 'M4')):
            data, at = planted(dist, 8)
            _, ops = self.check(data, dist)
            self.assertIn((form, at, 8, dist), ops, dist)
        data, at = planted(49152, 8)
        _, ops = self.check(data)
        self.assertEqual([o for o in matches(ops) if at <= o[1] < at + 8], [])

    def test_a_repeat_at_distance_one(self):
        # a byte repeated: matched one back, from its second byte, in one match to the end of the run
        rng = random.Random(2)
        head, tail = bytes(rng.randrange(255) for _ in range(20)), bytes(rng.randrange(1, 255) for _ in range(30))
        data = head + b'\xff' * 1000 + tail
        _, ops = self.check(data)
        self.assertIn(('M3', 21, 999, 1), ops)

    def test_matches_of_each_length(self):
        lengths = (4, 8, 9, 33, 34, 264, 265, 288, 289, 300)
        for length in lengths:
            # near (M2 up to 8, M3 beyond) and far (M4)
            for dist, form in ((length + 40, 'M2' if length <= 8 else 'M3'), (length + 20000, 'M4')):
                data, at = planted(dist, length)
                _, ops = self.check(data, (length, dist))
                self.assertIn((form, at, length, dist), ops, (length, dist))
        # one long match: a byte repeated, as M3 with its length in four extension bytes and more
        data = b'\x01\x02' + b'\x07' * 70001 + b'\x09' * 20
        _, ops = self.check(data)
        self.assertIn(('M3', 3, 70000, 1), ops)

    def test_literal_runs_of_each_length_between_matches(self):
        # 1 to 3 in the match before, 4 to 18 as one byte, then the extension; first runs as 17 + n up to 238
        rng = random.Random(9)
        for gap in (0, 1, 2, 3, 4, 5, 17, 18, 19, 20, 237, 238, 239, 272, 273, 274, 600):
            data = b''
            for _ in range(3):
                data += bytes(rng.randrange(1, 255) for _ in range(gap)) + b'\xff' * 12
            data += rng.randbytes(20)
            self.check(data, gap)

    def test_full_blocks_of_each_kind(self):
        rng = random.Random(4)
        kinds = dict(zeroes=bytes(BLOCK), random=rng.randbytes(BLOCK),
                     sparse=bytes(rng.randrange(256) if rng.random() < 0.05 else 0 for _ in range(BLOCK)),
                     words=b''.join(rng.choice([b'Texture2D', b'None', b'StaticMeshComponent', b'\x00\x00\x00\x00'])
                                    for _ in range(BLOCK // 4))[:BLOCK],
                     pattern=(bytes(range(256)) * (BLOCK // 256)))
        for name, data in kinds.items():
            self.assertEqual(len(data), BLOCK)
            stream, _ = self.check(data, name)
            if name != 'random':
                self.assertLess(len(stream), BLOCK // 2, name)


class StreamShape(unittest.TestCase):
    def blocks(self):
        rng = random.Random(8)
        yield rng.randbytes(10)
        yield bytes(13)
        yield bytes(14)
        yield bytes(5000)
        yield b'abcd' * 3000
        yield planted(30000, 300)[0]
        yield bytes(rng.randrange(256) if rng.random() < 0.3 else 0 for _ in range(BLOCK))

    def test_every_stream_ends_with_a_literal_run_and_the_end_marker(self):
        for data in self.blocks():
            stream = lzo1x.compress(data)
            ops = walk(stream)
            self.assertTrue(stream.endswith(b'\x11\x00\x00'))
            self.assertEqual(ops[-1][0], 'end')
            self.assertEqual(ops[-2][0], 'literal')
            # the last literal run is a run of its own, of the block's last 13 bytes at least, or the whole block
            self.assertGreaterEqual(ops[-2][2], min(len(data), lzo1x.TAIL))

    def test_no_match_starts_in_or_reaches_into_the_last_13_bytes(self):
        for data in self.blocks():
            for kind, at, length, dist in matches(walk(lzo1x.compress(data))):
                self.assertLessEqual(at + length, len(data) - lzo1x.TAIL)

    def test_blocks_of_13_bytes_or_fewer_are_one_literal_run(self):
        for n in range(1, 14):
            stream = lzo1x.compress(bytes(n))
            self.assertEqual(stream, lzo_literals(bytes(n)))

    def test_no_special_match_is_written(self):
        # walk() fails on an instruction below 16 after a literal run or a match's trailing literals: those are the
        # library's two- and three-byte special matches, which are never written
        rng = random.Random(12)
        for _ in range(40):
            parts = []
            for _ in range(30):
                parts.append(rng.randbytes(rng.randrange(0, 6)))
                parts.append(bytes([rng.randrange(256)]) * rng.randrange(4, 12))
            walk(lzo1x.compress(b''.join(parts) + rng.randbytes(20)))


class RealData(unittest.TestCase):
    def test_every_block_of_a_made_up_package(self):
        objects = [('Texture2D', 'T%d' % k, 0, bytes(range(k % 7, 200)) * (k + 1)) for k in range(12)]
        data, _ = made_up_package(objects=objects)
        for at in range(0, len(data), 1000):
            block = data[at:at + 1000]
            self.assertEqual(lzo1x.decompress(lzo1x.compress(block), len(block)), block, at)

    @unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
    def test_every_block_of_the_games_map(self):
        # the game's own URB_Bar: every block decoded, compressed and decoded again; ours comes within a few percent of
        # the game's own (the pass leaves the game's blocks as they are)
        raw = BAR.read_bytes()
        h = upkinfo.summary(raw)
        theirs = ours = 0
        for uo, us, co, cs in h['chunks']:
            _, _, _, blocks, at = decomp.read_chunk(raw, co)
            for c, u in blocks:
                block = lzo1x.decompress(raw[at:at + c], u)
                stream = lzo1x.compress(block)
                self.assertEqual(lzo1x.decompress(stream, u), block, (uo, at))
                walk(stream)
                theirs, ours = theirs + c, ours + len(stream)
                at += c
        self.assertLess(ours, theirs * 1.10)


if __name__ == '__main__':
    unittest.main()
