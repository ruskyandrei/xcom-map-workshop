"""Fixed-size edits of compressed packages in any chunk (baker design, stage 1)."""
import os
from pathlib import Path
import random
import struct
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import decomp  # noqa: E402
import lzo1x  # noqa: E402
import package_edit  # noqa: E402
from package_edit import lzo_literals, write_edited  # noqa: E402
import upkinfo  # noqa: E402

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
from upk_fixtures import made_up_package, uncompressed  # noqa: E402

# URB_Bar as shipped: XCOM_BAR_UPK, else the LWR install's (tools/viewer/settings.py); without it the tests skip
BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')


def fstr(s):
    return struct.pack('<i', len(s) + 1) + s.encode('latin1') + b'\0'


def summary(chunks):
    head = struct.pack('<IHHI', 0x9E2A83C1, 845, 64, 0) + fstr('None') + struct.pack('<I', 0)
    head += struct.pack('<11I', *([0] * 11)) + bytes(range(16))
    head += struct.pack('<I3I', 1, 1, 2, 3) + struct.pack('<III', 8916, 0, 2)
    head += struct.pack('<I', len(chunks)) + b''.join(struct.pack('<IIII', *c) for c in chunks)
    return head + struct.pack('<II', 0, 0)


def make_package(path, logical, chunk_sizes, block=300, encode=lambda k, data: lzo_literals(data)):
    """A synthetic compressed package: a summary, then the logical bytes split into LZO chunks, each block encoded by
    `encode(its index in the package, its bytes)` (default: a literal run, as the tools write)."""
    n = len(chunk_sizes)
    header_len = len(summary([(0, 0, 0, 0)] * n))
    uo0 = header_len - 16 * n
    bodies, pos, k = [], 0, 0
    for size in chunk_sizes:
        data = logical[pos:pos + size]
        blocks = [data[a:a + block] for a in range(0, size, block)]
        enc = [encode(k + j, b) for j, b in enumerate(blocks)]
        k += len(blocks)
        body = struct.pack('<IIII', 0x9E2A83C1, block, sum(map(len, enc)), size)
        body += b''.join(struct.pack('<II', len(e), len(b)) for e, b in zip(enc, blocks)) + b''.join(enc)
        bodies.append(body)
        pos += size
    entries, uo, co = [], uo0, header_len
    for size, body in zip(chunk_sizes, bodies):
        entries.append((uo, size, co, len(body)))
        uo += size
        co += len(body)
    raw = summary(entries) + b''.join(bodies)
    Path(path).write_bytes(raw)
    return uo0, entries


class LiteralEncoder(unittest.TestCase):
    def test_round_trips_short_long_and_full_blocks(self):
        rng = random.Random(7)
        for n in list(range(1, 600)) + [131071, 131072]:
            data = bytes(rng.randrange(256) for _ in range(n))
            self.assertEqual(lzo1x.decompress(lzo_literals(data), n), data, n)

    def test_refuses_empty(self):
        with self.assertRaises(ValueError):
            lzo_literals(b'')


class Overlapping(unittest.TestCase):
    def test_the_neighbours_find_what_a_scan_of_every_edit_finds(self):
        # (review finding 43) edits apart from each other, in any order; a new one meets one of them exactly when the
        # one before it or the one at or after it does
        rng = random.Random(3)
        edits, starts = {}, []
        for _ in range(400):
            off, size = rng.randrange(0, 5000), rng.randrange(1, 12)
            if any(o < off + size and off < o + len(d) for o, d in edits.items()):
                continue
            edits[off] = bytes(size)
            starts = sorted(edits)
        for _ in range(3000):
            off, size = rng.randrange(-20, 5020), rng.randrange(1, 40)
            found = package_edit.overlapping(edits, starts, off, size)
            every = [o for o, d in edits.items() if o < off + size and off < o + len(d)]
            self.assertEqual(found is not None, bool(every), (off, size))
            if found is not None:
                self.assertIn(found, every)
        self.assertIsNone(package_edit.overlapping({}, [], 10, 4))


class SyntheticPackage(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.dir.name, 'in.upk')
        self.dst = os.path.join(self.dir.name, 'out.upk')
        rng = random.Random(1)
        self.logical = bytes(rng.randrange(256) for _ in range(5000))
        self.uo0, self.entries = make_package(self.src, self.logical, [1500, 2000, 1500])
        self.full, _ = decomp.decompress_pkg(self.src)
        self.assertEqual(self.full[self.uo0:], self.logical)

    def tearDown(self):
        self.dir.cleanup()

    def decoded(self):
        full, h = decomp.decompress_pkg(self.dst)
        return full, h['chunks']

    def test_the_chunk_count_is_limited_before_expanding_the_table(self):
        with mock.patch.object(upkinfo, 'MAX_CHUNKS', 2):
            with self.assertRaisesRegex(ValueError, '3 chunks'):
                upkinfo.summary(Path(self.src).read_bytes())

    def test_a_kept_image_cannot_bypass_validation_of_the_file(self):
        raw = Path(self.src).read_bytes()
        h = upkinfo.summary(raw)
        # Keep the logical length, but truncate the last block.
        Path(self.dst).write_bytes(raw[:-1])
        with mock.patch.object(decomp, '_read_kept', return_value=self.full) as kept:
            with self.assertRaisesRegex(ValueError, 'chunk'):
                decomp.decompress_pkg(self.dst)
            with self.assertRaisesRegex(ValueError, 'chunk'):
                decomp.decompress_written(self.dst, raw, h, self.full)
            kept.assert_not_called()

    def test_the_memo_does_not_recheck_blocks_of_the_same_file(self):
        with mock.patch.object(decomp, 'read_chunk', side_effect=AssertionError('already checked')):
            self.assertEqual(decomp.decompress_pkg(self.src)[0], self.full)

    def test_a_kept_image_of_another_size_is_skipped_before_reading(self):
        path = Path(self.dir.name) / 'image.unpacked'
        with mock.patch.object(decomp, '_folders', return_value=[self.dir.name]):
            for size in (3, 5):
                path.write_bytes(bytes(size))
                with path.open('rb') as f:
                    with mock.patch.object(decomp, 'open', return_value=f), \
                            mock.patch.object(f, 'read', side_effect=AssertionError('wrong size')):
                        self.assertIsNone(decomp._read_kept('image', 4))
            path.write_bytes(b'good')
            self.assertEqual(decomp._read_kept('image', 4), b'good')

    def test_middle_chunk_edit_moves_later_chunks(self):
        off = self.entries[1][0] + 700
        report = write_edited(self.src, self.dst, [(off, b'\x01\x02\x03\x04')])
        full, chunks = self.decoded()
        expect = bytearray(self.full)
        expect[off:off + 4] = b'\x01\x02\x03\x04'
        self.assertEqual(full[self.uo0:], bytes(expect[self.uo0:]))
        self.assertEqual(chunks[0], self.entries[0])
        self.assertEqual([c[:2] for c in chunks], [c[:2] for c in self.entries])
        self.assertEqual(chunks[2][2], chunks[1][2] + chunks[1][3])
        self.assertEqual(report['blocksReencoded'], 1)
        self.assertEqual([c['index'] for c in report['chunksReencoded']], [1])
        self.assertEqual(report['sizeChange'], os.path.getsize(self.dst) - os.path.getsize(self.src))

    def test_readback_reuses_only_unchanged_blocks_and_agrees_with_a_cold_decode(self):
        raw = Path(self.src).read_bytes()
        off = self.entries[1][0] + 299
        cases = [('noop', self.full[off:off + 2], False), ('forced', self.full[off:off + 2], True),
                 ('changed', b'xy', False)]
        for name, data, force in cases:
            with self.subTest(name=name), mock.patch.object(decomp, 'decompress_written',
                                                             wraps=decomp.decompress_written) as read:
                write_edited(self.src, self.dst, [(off, data)], force=force, raw=raw)
                read.assert_called_once()
                self.assertEqual(read.call_args.args[3], self.full)
                written = Path(self.dst).read_bytes()
                image = decomp._decode(written, upkinfo.summary(written))
                self.assertEqual(image, self.full[:off] + data + self.full[off + len(data):])
                self.assertEqual(self.decoded()[0], image)

    def test_a_changed_source_cannot_be_paired_with_old_packed_bytes(self):
        raw = Path(self.src).read_bytes()
        make_package(self.src, b'new' + self.logical[3:], [1500, 2000, 1500])
        with self.assertRaisesRegex(ValueError, 'source'):
            write_edited(self.src, self.dst, [(self.entries[1][0], b'xy')], raw=raw)
        self.assertFalse(Path(self.dst).exists())

    def test_the_source_is_one_snapshot_even_when_replaced_while_editing(self):
        def edits():
            make_package(self.src, b'new' + self.logical[3:], [1500, 2000, 1500])
            yield self.entries[1][0], b'xy'

        write_edited(self.src, self.dst, edits())
        written = Path(self.dst).read_bytes()
        off = self.entries[1][0]
        self.assertEqual(decomp._decode(written, upkinfo.summary(written)), self.full[:off] + b'xy' + self.full[off + 2:])

    def test_a_kept_image_of_the_right_length_is_not_proof_of_source_bytes(self):
        wrong = self.full[:-1] + bytes([self.full[-1] ^ 1])
        with mock.patch.dict(decomp._MEMO, clear=True):
            with mock.patch.object(decomp, '_read_kept', return_value=wrong):
                self.assertEqual(decomp.decompress_pkg(self.src)[0], wrong)
            write_edited(self.src, self.dst, [(self.uo0, b'xy')])
            self.assertEqual(self.decoded()[0][-1], self.full[-1])

    def test_disk_faults_in_an_edited_or_reused_block_or_an_untouched_header_byte_are_refused(self):
        real = decomp.decompress_written

        def corrupt(path, *args, **kwargs):
            raw = bytearray(Path(path).read_bytes())
            clean = decomp._decode(raw, upkinfo.summary(raw))
            if chunk is None:
                at = 20      # terminating byte of the folder string, ignored by the summary reader
            else:
                co = upkinfo.summary(raw)['chunks'][chunk][2]
                at = decomp.read_chunk(raw, co)[4] + 5
            raw[at] ^= 1
            Path(path).write_bytes(raw)
            # A kept image with the expected contents but the damaged file's key must not
            # hide damage, even after the ordinary reader has put it into the memo.
            with mock.patch.object(decomp, '_read_kept', return_value=clean):
                if warm:
                    self.assertEqual(decomp.decompress_pkg(path)[0], clean)
                return real(path, *args, **kwargs)

        for warm in (False, True):
            for chunk in (0, 1, None):
                with self.subTest(chunk=chunk, warm=warm), mock.patch.dict(decomp._MEMO, clear=True), \
                        mock.patch.object(decomp, 'decompress_written', corrupt):
                    with self.assertRaisesRegex(ValueError, 'verification failed'):
                        write_edited(self.src, self.dst, [(self.entries[1][0], b'xy')])

    def test_edit_across_block_and_chunk_boundaries(self):
        off = self.entries[1][0] - 2
        data = b'\xAA' * 6
        report = write_edited(self.src, self.dst, [(off, data), (self.entries[1][0] + 299, b'\xBB\xBB')])
        full, _ = self.decoded()
        expect = bytearray(self.full)
        expect[off:off + 6] = data
        expect[self.entries[1][0] + 299:self.entries[1][0] + 301] = b'\xBB\xBB'
        self.assertEqual(full[self.uo0:], bytes(expect[self.uo0:]))
        self.assertEqual([c['index'] for c in report['chunksReencoded']], [0, 1])
        self.assertEqual(report['blocksReencoded'], 3)

    def test_forced_noop_reencodes_and_decodes_identically(self):
        off = self.entries[1][0] + 10
        report = write_edited(self.src, self.dst, [(off, self.full[off:off + 8])], force=True)
        full, _ = self.decoded()
        self.assertEqual(full[self.uo0:], self.full[self.uo0:])
        self.assertEqual(report['bytesChanged'], 0)
        self.assertEqual(report['blocksReencoded'], 1)

    def test_unforced_noop_leaves_file_identical(self):
        off = self.entries[2][0] + 10
        report = write_edited(self.src, self.dst, [(off, self.full[off:off + 8])])
        self.assertEqual(report['blocksReencoded'], 0)
        self.assertEqual(Path(self.dst).read_bytes(), Path(self.src).read_bytes())

    def test_refusals(self):
        mid = self.entries[1][0]
        bad = [
            [(mid, b'ab'), (mid + 1, b'cd')],            # overlap
            [(self.uo0 - 4, b'abcd')],                   # header, outside the chunks
            [(self.uo0 + len(self.logical) - 1, b'ab')],  # past the end
            [(mid, b'')],                                # empty
        ]
        for edits in bad:
            with self.assertRaises(ValueError, msg=edits):
                write_edited(self.src, self.dst, edits)
        with self.assertRaises(ValueError):
            write_edited(self.src, self.src, [(mid, b'ab')])

    def test_many_edits_reencode_the_blocks_they_meet_and_no_other(self):
        # (review finding 43) each chunk and block is tested against its neighbouring edits only
        rng = random.Random(7)
        edits, at = [], self.uo0
        while True:
            at += rng.randrange(1, 60)
            size = rng.randrange(1, 9)
            if at + size > self.uo0 + len(self.logical):
                break
            edits.append((at, bytes(rng.randrange(256) for _ in range(size))))
            at += size
        rng.shuffle(edits)
        report = write_edited(self.src, self.dst, edits)
        expect = bytearray(self.full)
        for off, data in edits:
            expect[off:off + len(data)] = data
        full, _ = self.decoded()
        self.assertEqual(full[self.uo0:], bytes(expect[self.uo0:]))
        self.assertEqual([c['index'] for c in report['chunksReencoded']], [0, 1, 2])
        self.assertEqual(report['edits'], len(edits))

    def test_refuses_trailing_data(self):
        with open(self.src, 'ab') as f:
            f.write(b'tail')
        with self.assertRaises(ValueError):
            write_edited(self.src, self.dst, [(self.entries[1][0], b'ab')])

    def test_the_actor_bakers_edits_are_written_by_it_in_blocks_of_any_size(self):
        # (review finding 52) bake_actor.rewrite is an edit list for write_edited; its own encoder refused blocks
        # under 19 bytes, and these are 10
        import bake_actor
        uo0, entries = make_package(self.src, self.logical, [1500, 2000, 1500], block=10)
        off = entries[1][0] + 703
        chunks, grew = bake_actor.rewrite(self.src, self.dst, [(off, b'\x05\x06\x07')])
        full, got = self.decoded()
        expect = bytearray(self.logical)
        expect[off - uo0:off - uo0 + 3] = b'\x05\x06\x07'
        self.assertEqual(full[uo0:], bytes(expect))
        self.assertEqual((chunks, [c[:2] for c in got]), (1, [c[:2] for c in entries]))
        self.assertEqual(grew, os.path.getsize(self.dst) - os.path.getsize(self.src))


class CompressWritten(unittest.TestCase):
    """compress_written (the compressed builds plan, stage S2; F-266): the literal blocks compressed, the game's
    copied, nothing else changed."""
    GAME = {1, 2, 6, 11}            # blocks encoded as the game's are (compressed); the rest literal, as the tools write
    NOISE = 9                       # a literal block of random bytes, which does not compress

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.dir.name, 'in.upk')
        self.dst = os.path.join(self.dir.name, 'out.upk')
        rng = random.Random(4)
        words = [b'StaticMeshComponent', b'None', b'\x00' * 8, b'LightMapTexture2D', b'\x01\x00\x00\x00']
        blocks = [b''.join(rng.choice(words) for _ in range(80))[:300] for _ in range(16)]
        blocks[self.NOISE] = rng.randbytes(300)
        self.logical = b''.join(blocks)
        encode = lambda k, data: lzo1x.compress(data) if k in self.GAME else lzo_literals(data)  # noqa: E731
        self.uo0, self.entries = make_package(self.src, self.logical, [1200, 1500, 2100], encode=encode)
        self.raw = Path(self.src).read_bytes()

    def tearDown(self):
        self.dir.cleanup()

    def blocks(self, raw):
        return decomp.blocks_of(raw, upkinfo.summary(raw))

    def test_the_result_decodes_to_the_same_image(self):
        report = package_edit.compress_written(self.src, self.dst)
        out = Path(self.dst).read_bytes()
        full, h = decomp.decompress_pkg(self.dst)
        self.assertEqual(full[self.uo0:], self.logical)
        self.assertEqual({k: v for k, v in h.items() if k != 'chunks'},
                         {k: v for k, v in upkinfo.summary(self.raw).items() if k != 'chunks'})
        self.assertEqual(report, dict(report, blocks=16 - len(self.GAME), compressed=16 - len(self.GAME) - 1,
                                      before=len(self.raw), after=len(out), written=True))
        self.assertLess(len(out), len(self.raw))

    def test_workers_encode_the_same_package_including_unread_spans(self):
        content = bytes(range(256)) * 9000
        start, _ = make_package(self.src, content, [1 << 20, len(content) - (1 << 20)], block=1 << 17)
        edits = [(start + (1 << 20) - 5, bytes(43))]
        package_edit.compress_written(self.src, self.dst, edits)
        expected = Path(self.dst).read_bytes()
        package_edit.compress_written(self.src, self.dst, edits, parallel=True)
        self.assertEqual(expected, Path(self.dst).read_bytes())

    def test_parallel_decode_uses_file_content_and_ignores_a_failed_hint(self):
        with mock.patch.dict(os.environ, {decomp.WORK_ENV: self.dir.name}), mock.patch('os.cpu_count', return_value=4):
            paths = [self.src, Path(self.dir.name) / 'missing', Path(self.dir.name) / 'another']
            make_package(paths[2], b'abc' * 100, [300])
            decomp.predecode(paths)
            self.assertEqual(len(list(Path(self.dir.name).glob('*.unpacked'))), 2)
            with mock.patch.object(decomp, '_decode', side_effect=AssertionError):
                self.assertEqual(decomp.decompress_pkg(self.src)[0][self.uo0:], self.logical)
            make_package(self.src, b'xyz' * 100, [300])
            self.assertTrue(decomp.decompress_pkg(self.src)[0].endswith(b'xyz'))

    def test_compact_pass_uses_exact_final_bytes_even_across_unread_ranges(self):
        start = self.uo0
        edits = [(start + 290, bytes(40))]
        fast = Path(self.dir.name) / 'fast.upk'
        package_edit.compress_written(self.src, fast, edits)
        result = package_edit.compress_written(self.src, self.dst, edits, compact=True)
        out = Path(self.dst).read_bytes()
        self.assertEqual(result['savedBytes'], fast.stat().st_size - len(out))
        self.assertGreater(result['savedBytes'], 0)
        self.assertEqual(decomp.decompress_pkg(fast)[0][start:], decomp.decompress_pkg(self.dst)[0][start:])
        before = self.blocks(fast.read_bytes())
        for off, (n, _, size) in self.blocks(out).items():
            self.assertEqual(n, before[off][0])
            self.assertLessEqual(size, before[off][2])
        second = Path(self.dir.name) / 'again.upk'
        again = package_edit.compress_written(self.dst, second, edits, compact=True)
        self.assertFalse(again['written'])
        self.assertEqual(again['savedBytes'], 0)

    def test_worker_failure_after_a_batch_restarts_in_order_without_duplicate_output(self):
        chunks = [bytes([n]) * 32768 for n in range(7)]
        parts = [(memoryview(lzo1x.compress(block)), len(block)) for block in chunks]
        seen = []

        def send(encoder, batch, chunksize):
            self.assertTrue(all(isinstance(data, bytes) for data, _ in batch))
            seen.append(len(batch))
            if len(seen) == 2:
                raise OSError('worker unavailable')
            return map(encoder, batch)

        with mock.patch('concurrent.futures.ProcessPoolExecutor') as pool, mock.patch.object(os, 'cpu_count', return_value=8), \
                mock.patch.object(package_edit, 'WORK_BATCH', 4):
            pool.return_value.__enter__.return_value.map.side_effect = send
            result = package_edit._compress_blocks(parts, True, package_edit._compact_block, total=2 << 20)
        self.assertEqual(seen, [4, 3])
        self.assertEqual(result, list(map(package_edit._compact_block, parts)))

    @mock.patch.object(package_edit, 'WORK_BATCH', 5)
    def test_compact_workers_and_already_encoded_inputs(self):
        data = b''.join(b'abcdabce12345678' * 8191 + bytes([k]) * 16 for k in range(18))
        make_package(self.src, data, [1 << 20, len(data) - (1 << 20)], block=1 << 17,
                     encode=lambda i, part: lzo1x.compress(part))
        for parallel in (False, True):
            result = package_edit.compress_written(self.src, self.dst, compact=True, parallel=parallel)
            self.assertEqual(result['blocks'], 0)
            if result['written']:
                self.assertLess(result['after'], result['before'])
            actual = Path(self.dst if result['written'] else self.src).read_bytes()
            if not parallel:
                expected = actual
            self.assertEqual(expected, actual)
        with mock.patch.object(lzo1x, 'compress_compact', lambda part: lzo1x.compress(bytes(len(part)))):
            with self.assertRaisesRegex(ValueError, 'does not decode'):
                package_edit.compress_written(self.src, self.dst, compact=True)

    def test_the_games_blocks_and_the_one_that_does_not_compress_are_the_same_bytes(self):
        package_edit.compress_written(self.src, self.dst)
        out = Path(self.dst).read_bytes()
        before, after = self.blocks(self.raw), self.blocks(out)
        self.assertEqual(sorted(before), sorted(after))
        for k, uo in enumerate(sorted(before)):
            (u, at, c), (u2, at2, c2) = before[uo], after[uo]
            self.assertEqual(u, u2)
            if k in self.GAME or k == self.NOISE:
                self.assertEqual(out[at2:at2 + c2], self.raw[at:at + c], k)
            else:
                self.assertLess(c2, c, k)

    def test_the_chunk_table_adds_up(self):
        package_edit.compress_written(self.src, self.dst)
        out = Path(self.dst).read_bytes()
        chunks = upkinfo.summary(out)['chunks']
        package_edit.check_layout(out, chunks)
        self.assertEqual([c[:2] for c in chunks], [c[:2] for c in self.entries])
        self.assertEqual(chunks[0][2], self.entries[0][2])
        for uo, us, co, cs in chunks:
            tag, bsz, usum, blocks, at = package_edit.read_chunk(out, co)
            self.assertEqual((usum, at + sum(c for c, _ in blocks) - co), (us, cs))
        table = package_edit.chunk_table_offset(out, chunks)
        self.assertEqual(out[:table], self.raw[:table])

    def test_a_second_run_changes_nothing(self):
        package_edit.compress_written(self.src, self.dst)
        again = os.path.join(self.dir.name, 'again.upk')
        report = package_edit.compress_written(self.dst, again)
        self.assertEqual(report, dict(report, blocks=1, compressed=0, written=False))
        self.assertFalse(os.path.exists(again))

    def test_a_package_with_no_literal_block_is_left_alone(self):
        # (the random block too would be literal by its sizes, whoever wrote it: it is zeroes here)
        logical = self.logical[:300 * self.NOISE] + bytes(300) + self.logical[300 * (self.NOISE + 1):]
        make_package(self.src, logical, [1200, 1500, 2100], encode=lambda k, data: lzo1x.compress(data))
        report = package_edit.compress_written(self.src, self.dst)
        self.assertEqual((report['blocks'], report['compressed'], report['written']), (0, 0, False))
        self.assertEqual(report['after'], report['before'])
        self.assertFalse(os.path.exists(self.dst))

    def test_writing_over_the_input_is_refused(self):
        with self.assertRaises(ValueError):
            package_edit.compress_written(self.src, self.src)
        self.assertEqual(Path(self.src).read_bytes(), self.raw)

    def test_a_package_stored_uncompressed_is_written_compressed(self):
        flat, offsets = flat_package([300, 200_000, 40])
        Path(self.src).write_bytes(flat)
        report = package_edit.compress_written(self.src, self.dst)
        full, h = decomp.decompress_pkg(self.dst)
        self.assertEqual(h['compflags'], package_edit.COMPRESS_LZO)
        self.assertEqual(full[h['nameoff']:], flat[h['nameoff']:])
        self.assertTrue(report['written'])

    def test_a_block_that_would_not_decode_to_its_bytes_fails_the_pass(self):
        # the read-back decodes every block compressed and compares it with the block it came from: a compressor
        # that wrote another block's stream is caught, and its error says where
        real = lzo1x.compress
        with mock.patch.object(lzo1x, 'compress', lambda data: real(bytes(reversed(data)))):
            with self.assertRaisesRegex(ValueError, 'does not decode to its bytes'):
                package_edit.compress_written(self.src, self.dst)


class UnreadBytes(unittest.TestCase):
    """The bytes nothing reads, set to zero before the pass (the compressed builds plan, stage S5; F-274): every export
    and table the same bytes, the rest zero, nothing moved."""
    DEAD = 100              # the last bytes of the second export's data, past the size its entry gives

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.dir.name, 'in.upk')
        self.dst = os.path.join(self.dir.name, 'out.upk')
        rng = random.Random(6)
        bodies = [b'MeshData' * 9000, b'GAMEBLOCK' + b'\x07' * 40000 + rng.randbytes(500), b'Texels!!' * 30000]
        self.flat, self.places = made_up_package([('StaticMesh', 'Thing_%d' % k, 0, body) for k, body in enumerate(bodies)])
        self.flat = bytearray(self.flat)
        # an old copy nothing reads: past the second export's size, and after the last export's data
        at = self.places['export_at'][1] + 32
        struct.pack_into('<I', self.flat, at, struct.unpack_from('<I', self.flat, at)[0] - self.DEAD)
        self.flat = bytes(self.flat) + rng.randbytes(3000)

    def tearDown(self):
        self.dir.cleanup()

    def write(self, flat, encode=None):
        """The package in the cooked maps' layout, each block literal or, by `encode(its bytes)`, encoded otherwise."""
        raw = package_edit.compressed_layout(flat)
        if encode:
            h = upkinfo.summary(raw)
            full = decomp._decode(raw, h)
            entries, bodies, co = [], [], h['chunks'][0][2]
            for uo, us, _, _ in h['chunks']:
                part = full[uo:uo + us]
                blocks = [part[k:k + package_edit.BLOCK_SIZE] for k in range(0, us, package_edit.BLOCK_SIZE)]
                enc = [encode(b) or lzo_literals(b) for b in blocks]
                body = struct.pack('<IIII', package_edit.CHUNK_TAG, package_edit.BLOCK_SIZE, sum(map(len, enc)), us)
                bodies.append(body + b''.join(struct.pack('<II', len(e), len(b)) for e, b in zip(enc, blocks)) + b''.join(enc))
                entries.append((uo, us, co, len(bodies[-1])))
                co += len(bodies[-1])
            head = bytearray(raw[:h['chunks'][0][2]])
            table = package_edit.chunk_table_offset(raw, h['chunks'])
            for k, e in enumerate(entries):
                struct.pack_into('<IIII', head, table + 4 + 16 * k, *e)
            raw = bytes(head) + b''.join(bodies)
        Path(self.src).write_bytes(raw)
        return raw

    def covered(self, full, h):
        _, _, exports = upkinfo.tables(full, h)
        return list(upkinfo.table_spans(full, h).values()) + [(e['off'], e['off'] + e['size']) for e in exports]

    def test_the_tables_are_where_the_package_has_them(self):
        places = made_up_package([('StaticMesh', 'Thing', 0, b'body')])[1]
        data = made_up_package([('StaticMesh', 'Thing', 0, b'body')])[0]
        spans = upkinfo.table_spans(data, upkinfo.summary(data))
        self.assertEqual(spans, dict(names=(places['names'], places['imports']), imports=(places['imports'], places['exports']),
                                     exports=(places['exports'], places['depends']), depends=(places['depends'], places['end'])))

    def test_a_package_as_the_game_cooks_it_has_no_unread_bytes(self):
        data = made_up_package([('StaticMesh', 'Thing_%d' % k, 0, b'x' * 100) for k in range(3)])[0]
        self.assertEqual(package_edit.unread_spans(data, upkinfo.summary(data)), [])

    def test_the_unread_bytes_are_zero_and_every_export_and_table_the_same(self):
        self.write(self.flat)
        full, h = decomp.decompress_pkg(self.src)
        spans = package_edit.unread_spans(full, h)
        end2 = self.places['end'] + len(b'MeshData' * 9000) + len(b'GAMEBLOCK') + 500 + 40000
        self.assertEqual(spans, [(end2 - self.DEAD, end2), (len(full) - 3000, len(full))])
        report = package_edit.compress_package(self.src, self.dst)
        out, h2 = decomp.decompress_pkg(self.dst)
        self.assertEqual(len(out), len(full))
        for a, b in self.covered(out, h2):
            self.assertEqual(out[a:b], full[a:b], (a, b))
        for a, b in spans:
            self.assertEqual(out[a:b], bytes(b - a))
        self.assertEqual((report['zeroable'], report['unread']), (3100, 3100))
        alone = os.path.join(self.dir.name, 'alone.upk')
        package_edit.compress_written(self.src, alone)
        self.assertLess(os.path.getsize(self.dst), os.path.getsize(alone))

    def test_a_block_of_the_games_is_written_with_them_only_when_smaller(self):
        # the block holding GAMEBLOCK is the game's (compressed); ours of it, zeroed, is made longer than the game's
        real = lzo1x.compress
        raw = self.write(self.flat, encode=lambda b: real(b) if b'GAMEBLOCK' in b else None)
        full, h = decomp.decompress_pkg(self.src)
        game = [uo for uo, (u, at, c) in decomp.blocks_of(raw, h).items() if c < u]
        self.assertEqual(len(game), 1)
        with mock.patch.object(lzo1x, 'compress', lambda b: lzo_literals(b) if b'GAMEBLOCK' in b else real(b)):
            package_edit.compress_package(self.src, self.dst)
        out, _ = decomp.decompress_pkg(self.dst)
        before, after = decomp.blocks_of(raw, h), decomp.blocks_of(Path(self.dst).read_bytes(), upkinfo.summary(Path(self.dst).read_bytes()))
        (u, at, c), (u2, at2, c2) = before[game[0]], after[game[0]]
        self.assertEqual(Path(self.dst).read_bytes()[at2:at2 + c2], raw[at:at + c])       # the game's bytes kept
        (a, b), tail = package_edit.unread_spans(full, h)
        self.assertEqual(out[a:b], full[a:b])               # its unread bytes as they were
        self.assertNotEqual(full[a:b], bytes(b - a))
        self.assertEqual(out[tail[0]:tail[1]], bytes(tail[1] - tail[0]))      # the literal block's zeroed
        # unhindered, ours of it zeroed is smaller than the game's: written so
        package_edit.compress_package(self.src, self.dst)
        out, _ = decomp.decompress_pkg(self.dst)
        self.assertEqual(out[a:b], bytes(b - a))

    def test_a_package_with_tables_this_does_not_read_is_compressed_as_it_is(self):
        flat = bytearray(self.flat)
        struct.pack_into('<I', flat, self.places['counts']['names'] + 40, 1234)     # a thumbnail table's offset
        self.write(bytes(flat))
        self.assertIsNone(package_edit.unread_spans(*decomp.decompress_pkg(self.src)))
        report = package_edit.compress_package(self.src, self.dst)
        self.assertIn('thumbnail table', report['unreadNote'])
        self.assertEqual((report['zeroable'], report['unread']), (0, 0))
        (out, h), (full, _) = decomp.decompress_pkg(self.dst), decomp.decompress_pkg(self.src)
        self.assertEqual(out[h['chunks'][0][0]:], full[h['chunks'][0][0]:])       # the old copies as they were

    def test_an_export_outside_the_package_leaves_the_unread_bytes_and_says_why(self):
        flat = bytearray(self.flat)
        struct.pack_into('<I', flat, self.places['export_at'][2] + 36, len(flat) + 10)     # its data past the end
        self.write(bytes(flat))
        report = package_edit.compress_package(self.src, self.dst)
        self.assertIn('could not be read', report['unreadNote'])
        self.assertTrue(report['written'])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class GamesOwnMapUnread(unittest.TestCase):
    def test_the_games_map_is_its_tables_and_exports_and_nothing_else(self):
        # what unread_spans calls unread is only what the tools leave: the game's cooker leaves no byte of URB_Bar that
        # no export or table covers (nor of LSmallScout_River, EWI_ChryssalidHive, LAbductor_FarmOutskirts, read once)
        full, h = decomp.decompress_pkg(str(BAR))
        self.assertEqual(package_edit.unread_spans(full, h), [])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class RealMap(unittest.TestCase):
    """A forced no-op on one lightmap record in a middle chunk of URB_Bar (the C0 build, not its game check)."""

    def test_forced_noop_on_a_lightmap_record(self):
        sys.path.insert(0, str(HERE.parent))
        import lighting_records as lighting
        p = lighting.Package(BAR)
        h = upkinfo.summary(BAR.read_bytes())
        index = next(i for i in range(1, len(p.exports) + 1)
                     if p.cls(i) == 'StaticMeshComponent' and p.name(i).startswith('TheWorld.')
                     and lighting.component_record(p, i)['lods'])
        start = p.exports[index - 1]['off']
        chunk = next(k for k, (uo, us, co, cs) in enumerate(h['chunks']) if uo <= start < uo + us)
        self.assertLess(chunk, len(h['chunks']) - 1, 'want a middle chunk so later chunks move')
        with tempfile.TemporaryDirectory() as d:
            dst = os.path.join(d, 'URB_Bar.upk')
            report = write_edited(str(BAR), dst, [(start, p.data[start:start + 16])], force=True)
            self.assertEqual(report['bytesChanged'], 0)
            self.assertGreater(report['sizeChange'], 0)
            q = lighting.Package(dst)
            self.assertEqual(q.data[h['chunks'][0][0]:], p.data[h['chunks'][0][0]:])
            self.assertEqual(lighting.component_record(q, index), lighting.component_record(p, index))


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class UncompressedMap(unittest.TestCase):
    """A map stored uncompressed (DLC2_3_Furies.upk as LWR ships it; a build of it crashed: the writers took only
    compressed maps) is put in the compressed cooked maps' layout first; here the bar, uncompressed."""

    @classmethod
    def setUpClass(cls):
        cls.raw = BAR.read_bytes()
        cls.h = upkinfo.summary(cls.raw)
        cls.full, _ = decomp.decompress_pkg(str(BAR))
        cls.flat = uncompressed(BAR)
        cls.lo = cls.h['chunks'][0][0]

    def test_the_layout_is_the_cooked_maps(self):
        self.assertEqual(upkinfo.summary(self.flat)['chunks'], [])
        out = package_edit.compressed_layout(self.flat)
        h = upkinfo.summary(out)
        # every summary field as the cooked map has it, its flags and compression flags too, but the chunk table
        self.assertEqual({k: v for k, v in h.items() if k != 'chunks'},
                         {k: v for k, v in self.h.items() if k != 'chunks'})
        self.assertEqual(h['chunks'][0][:2], self.h['chunks'][0][:2])     # the header's tables whole, in the first
        self.assertEqual(h['chunks'][0][:2], (h['nameoff'], h['headersize'] - h['nameoff']))
        self.assertEqual(h['chunks'][0][2], self.h['chunks'][0][0] + 16 * len(h['chunks']))
        package_edit.check_layout(out, h['chunks'])
        self.assertEqual(decomp._decode(out, h)[self.lo:], self.full[self.lo:])
        # chunks cut only where an export's data starts, none past the limit but for one export
        _, _, exps = upkinfo.tables(self.full, self.h)
        starts = {e['off']: e['size'] for e in exps if e['size']}
        for uo, us, co, cs in h['chunks'][1:]:
            self.assertIn(uo, starts)
            self.assertTrue(us <= package_edit.CHUNK_UNCOMPRESSED or us == starts[uo], (uo, us))
            self.assertEqual(package_edit.read_chunk(out, co)[1], package_edit.BLOCK_SIZE)

    def test_a_compressed_package_is_returned_as_it_is(self):
        self.assertIs(package_edit.compressed_layout(self.raw), self.raw)

    def test_an_edit_of_an_uncompressed_map_is_written_compressed(self):
        start = self.h['chunks'][3][0] + 100
        with tempfile.TemporaryDirectory() as d:
            src, dst = os.path.join(d, 'flat.upk'), os.path.join(d, 'out.upk')
            Path(src).write_bytes(self.flat)
            report = write_edited(src, dst, [(start, b'XCOM')])
            full, h = decomp.decompress_pkg(dst)
            self.assertEqual(h['compflags'], package_edit.COMPRESS_LZO)
            self.assertEqual(full[start:start + 4], b'XCOM')
            self.assertEqual(full[self.lo:start] + full[start + 4:], self.full[self.lo:start] + self.full[start + 4:])
            self.assertEqual(report['bytesChanged'], sum(a != b for a, b in zip(self.full[start:start + 4], b'XCOM')))


def flat_package(sizes, seed=5):
    """A synthetic package stored uncompressed: a v845 summary with no chunks, a name table, an export table and its
    depends, then each export's data (random bytes of `sizes`). Returns (its bytes, the export data's offsets)."""
    rng = random.Random(seed)
    names = b''.join(fstr(n) + struct.pack('<Q', 0) for n in ('None', 'Core', 'Thing'))

    def head(nameoff, expoff, dependsoff, headersize):
        out = struct.pack('<IHHI', 0x9E2A83C1, 845, 64, headersize) + fstr('None') + struct.pack('<I', 0x8)
        out += struct.pack('<11I', 3, nameoff, len(sizes), expoff, 0, 0, dependsoff, 0, 0, 0, 0) + bytes(range(16))
        out += struct.pack('<I3I', 1, len(sizes), 3, 0) + struct.pack('<III', 8916, 0, 0)
        return out + struct.pack('<I', 0) + struct.pack('<II', 0, 0)       # no chunks, the package source, no extra

    size0 = len(head(0, 0, 0, 0))
    nameoff = size0
    expoff = nameoff + len(names)
    dependsoff = expoff + 68 * len(sizes)
    headersize = dependsoff + 4 * len(sizes)
    offsets, at = [], headersize
    for n in sizes:
        offsets.append(at)
        at += n
    table = b''.join(struct.pack('<iiiiiiQIIII', 0, 0, 0, 2, k, 0, 0, n, off, 0, 0) + bytes(16) + struct.pack('<I', 0)
                     for k, (n, off) in enumerate(zip(sizes, offsets)))
    data = b''.join(bytes(rng.randrange(256) for _ in range(n)) if n < 4096 else rng.randbytes(n) for n in sizes)
    raw = head(nameoff, expoff, dependsoff, headersize) + names + table + bytes(4 * len(sizes)) + data
    assert len(raw) == at
    return raw, offsets


class SyntheticUncompressed(unittest.TestCase):
    """The uncompressed-map layout on a synthetic package (review finding 62: UncompressedMap needs URB_Bar): the
    summary keeps every field but its flags and chunks, the header's tables are the first chunk, the export data
    is cut only where an export starts and into chunks of up to CHUNK_UNCOMPRESSED (an export bigger than that gets
    one to itself), and an edit of it is written compressed."""
    SIZES = [300, 700_000, 500_000, 1_300_000, 40]

    @classmethod
    def setUpClass(cls):
        cls.flat, cls.offsets = flat_package(cls.SIZES)
        cls.h = upkinfo.summary(cls.flat)

    def test_the_layout_is_the_cooked_maps(self):
        out = package_edit.compressed_layout(self.flat)
        h = upkinfo.summary(out)
        self.assertEqual({k: v for k, v in h.items() if k not in ('chunks', 'flags', 'compflags')},
                         {k: v for k, v in self.h.items() if k not in ('chunks', 'flags', 'compflags')})
        self.assertEqual(int(h['flags'], 16), int(self.h['flags'], 16) | package_edit.STORE_COMPRESSED)
        self.assertEqual(h['compflags'], package_edit.COMPRESS_LZO)
        start, end = h['nameoff'], h['headersize']
        self.assertEqual([c[:2] for c in h['chunks']],
                         [(start, end - start), (self.offsets[0], 300 + 700_000), (self.offsets[2], 500_000),
                          (self.offsets[3], 1_300_000), (self.offsets[4], 40)])
        package_edit.check_layout(out, h['chunks'])
        self.assertEqual(decomp._decode(out, h)[start:], self.flat[start:])
        for uo, us, co, cs in h['chunks']:
            self.assertEqual(package_edit.read_chunk(out, co)[1], package_edit.BLOCK_SIZE)
        self.assertIs(package_edit.compressed_layout(out), out)          # a compressed package is returned as it is

    def test_an_edit_is_written_compressed(self):
        at = self.offsets[3] + 1000
        with tempfile.TemporaryDirectory() as d:
            src, dst = os.path.join(d, 'flat.upk'), os.path.join(d, 'out.upk')
            Path(src).write_bytes(self.flat)
            for raw in (None, package_edit.compressed_layout(self.flat)):
                write_edited(src, dst, [(at, b'XCOM')], raw=raw)
                full, h = decomp.decompress_pkg(dst)
                self.assertEqual(full, decomp._decode(Path(dst).read_bytes(), h))
        self.assertEqual(h['compflags'], package_edit.COMPRESS_LZO)
        expect = bytearray(self.flat)
        expect[at:at + 4] = b'XCOM'
        self.assertEqual(full[h['nameoff']:], bytes(expect[h['nameoff']:]))

    def test_a_package_not_laid_out_as_a_cooked_map_is_refused(self):
        bad = bytearray(self.flat)
        struct.pack_into('<I', bad, 8, self.offsets[0] + 10)          # a header size past the first export's data
        with self.assertRaises(ValueError):
            package_edit.compressed_layout(bytes(bad))


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class PatchWriters(unittest.TestCase):
    """The tile seeder and the link mover write through write_edited (review finding 52): any chunk, an uncompressed
    map too, and only the bytes they mean to change."""

    @classmethod
    def setUpClass(cls):
        import world_links
        cls.full, cls.h = decomp.decompress_pkg(str(BAR))
        cls.blob, cls.names, cls.pkg = world_links.read_input(str(BAR))
        cls.cont = cls.pkg['cont']
        cls.dims, cls.static_at, _ = world_links.static_tiles(cls.blob)
        cls.lo = cls.h['chunks'][0][0]

    def static_flags(self, path):
        import world_links
        full, _ = decomp.decompress_pkg(path)
        blob = full[self.cont['off']:self.cont['off'] + self.cont['size']]
        dims, where, _ = world_links.static_tiles(blob)
        return full, {t: struct.unpack_from('<IB', blob, at) for t, at in where.items()}

    def seeded(self, src):
        import seed_tiles
        box = [(x, y, z) for x in range(10, 21) for y in range(10, 21) for z in range(0, 4)]
        with tempfile.TemporaryDirectory() as d:
            dst = os.path.join(d, 'seeded.upk')
            changed, already, dims = seed_tiles.seed_package(src, dst, box)
            full, flags = self.static_flags(dst)
            note = Path(dst + '.seeded.txt').read_text().splitlines()
        return changed, already, dims, full, flags, note

    def test_seeds_go_on_the_empty_tiles_and_nowhere_else(self):
        changed, already, dims, full, flags = self.seeded(str(BAR))[:5]
        before = self.static_flags(str(BAR))[1]
        self.assertEqual(dims, self.dims)
        self.assertTrue(changed and already)
        for x, y, z, old, new, present in changed:
            self.assertEqual((before[(x, y, z)], flags[(x, y, z)]), ((old, present), (old | 1, 1)))
        seeded = {r[:3] for r in changed}
        self.assertEqual({t: v for t, v in flags.items() if t not in seeded},
                         {t: v for t, v in before.items() if t not in seeded})
        # nothing else in the package changed (the summary's chunk table aside)
        expect = bytearray(self.full)
        for t in seeded:
            at = self.cont['off'] + self.static_at[t]
            expect[at:at + 5] = full[at:at + 5]
        self.assertEqual(full[self.lo:], bytes(expect[self.lo:]))

    def test_an_uncompressed_map_is_seeded_as_the_compressed_one(self):
        with tempfile.TemporaryDirectory() as d:
            flat = os.path.join(d, 'flat.upk')
            Path(flat).write_bytes(uncompressed(BAR))
            got = self.seeded(flat)
        want = self.seeded(str(BAR))
        self.assertEqual(got[:3], want[:3])
        self.assertEqual(got[3][self.lo:], want[3][self.lo:])
        self.assertEqual(got[5], want[5])

    def test_moved_links_are_the_only_change(self):
        import world_links
        link = next(l for l in world_links.all_links(world_links.parse_container(self.blob)) if l['obj'])
        new = bytearray(self.blob)
        struct.pack_into('<f', new, link['off'] + 12, link['cost'] + 1.0)
        with tempfile.TemporaryDirectory() as d:
            dst = os.path.join(d, 'links.upk')
            grew = world_links.write_package(self.pkg, dst, bytes(new))
            back, _, _ = world_links.read_input(dst)
            full, _ = decomp.decompress_pkg(dst)
            self.assertEqual(grew, os.path.getsize(dst) - BAR.stat().st_size)
        self.assertEqual(back, bytes(new))
        o, end = self.cont['off'], self.cont['off'] + self.cont['size']
        self.assertEqual(full[self.lo:o] + full[end:], self.full[self.lo:o] + self.full[end:])


if __name__ == '__main__':
    unittest.main()
