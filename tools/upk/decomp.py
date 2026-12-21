"""Decompress a fully-compressed UE3 package (LZO) into a flat package image.

Decoding is pure Python and slow (URB_Bar: over a second), and a build opens the same map many times, in many
processes. So a decoded image is kept, by the SHA-256 of the compressed file it came from:
- in this process, the last few (MEMO_SIZE);
- on disk, when the environment names a folder: XCOM_UNPACKED (read and written: a build's work folder) and
  XCOM_UNPACKED_KEEP (read; written only by `keep`: the pristine maps a later build opens again). A kept image is
  <versioned digest>.unpacked, written beside its final name and moved into place, and is used only if it has the length the
  package's chunk table gives. Without the variables nothing is read or written on disk.
Both the growing and fixed-size writers reuse unchanged blocks when decoding their output
(decompress_written). An edit's verification requires proven blocks on both sides.
"""
import collections
import contextlib
import hashlib
import os
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lzo1x  # noqa: E402
import upkinfo  # noqa: E402

MEMO_SIZE = 4
WORK_ENV, KEEP_ENV = 'XCOM_UNPACKED', 'XCOM_UNPACKED_KEEP'
KEEP_FILES = 12         # the kept folder's newest images stay (prune_kept)
_MEMO = collections.OrderedDict()       # sha256 -> (image, every block proven from these bytes)
# what this process did (the build's timings read it): packages decoded whole, taken from this process's memo or from
# a kept image, and packages written from a source decoded with the source's blocks reused (decompress_written);
# seconds is the decoding of both kinds
STATS = dict(decoded=0, memo=0, disk=0, written=0, seconds=0.0)


CHUNK_TAG = 0x9E2A83C1
# The Workshop reads absolute in-package bulk offsets as signed 32-bit values (native_fields.bulk_record).
# Cap table expansion too: even a 2 GiB image at the cooker's 128 KiB uses only 16,384 full blocks.
MAX_IMAGE = (1 << 31) - 1
MAX_BLOCKS = 1 << 16


def read_chunk(b, co):
    """The compressed chunk whose header is at `co` in `b`, checked: (tag, block size, its uncompressed size, its
    blocks' (packed, unpacked) sizes, where the first block starts). Refused (ValueError): another tag, a block size
    of 0, a block table that does not add up to the header's two sizes, and a header or blocks running past the end
    of `b`. The one reader of a chunk header (review finding 52): the map decode here, upkinfo.load's packages
    compressed whole, package_edit's writers (package_grow's through them) and texture.decompress_payload's bulk
    data."""
    if co < 0 or co + 16 > len(b):
        raise ValueError(f'chunk header at {co} cut short')
    tag, bsz, csum, usum = struct.unpack_from('<IIII', b, co)
    if tag != CHUNK_TAG or bsz == 0:
        raise ValueError(f'bad chunk header at {co}')
    nb = (usum + bsz - 1) // bsz
    if nb > MAX_BLOCKS:
        raise ValueError(f'chunk at {co}: {nb} blocks exceed the supported {MAX_BLOCKS}')
    at = co + 16 + 8 * nb
    if at > len(b):
        raise ValueError(f'chunk at {co}: block table cut short')
    blocks = [struct.unpack_from('<II', b, co + 16 + 8 * k) for k in range(nb)]
    if sum(c for c, _ in blocks) != csum or sum(u for _, u in blocks) != usum:
        raise ValueError(f'chunk at {co}: block table does not add up')
    if at + csum > len(b):
        raise ValueError(f'chunk at {co} cut short')
    return tag, bsz, usum, blocks, at


def lzo_chunk(b, co):
    """A package chunk. The bulk reader also handles zlib, so LZO-specific limits belong here."""
    _, bsz, size, blocks, at = read_chunk(b, co)
    if not 0 < size <= MAX_IMAGE:
        raise ValueError(f'chunk at {co}: unsupported uncompressed size {size}')
    for k, (c, u) in enumerate(blocks):
        # Each length extension byte in LZO1X adds at most 255 output bytes. Short instructions
        # and literals yield less. A legitimate block of repeated data can approach this ratio.
        if not 0 < u <= bsz or u > 255 * c:
            raise ValueError(f'chunk at {co}: block {k} cannot expand from {c} to {u} bytes (block size {bsz})')
    return size, blocks, at


def _layout(b, h):
    """Return (decoded length, chunks in logical order) only after checking both sets of spans.

    A writer needs contiguous chunks ending at EOF. The reader allows padding and a trailer, but
    the prefix must come from the file and the total padding cannot exceed the file's length.
    """
    rows = h['chunks']
    if not rows:
        raise ValueError('missing chunk table')
    physical = 0
    for uo, us, co, cs in sorted(rows, key=lambda row: row[2]):
        if co < physical or cs <= 0 or co + cs > len(b):
            raise ValueError(f'chunk at {co}: physical span of {cs} bytes overlaps or runs outside the file')
        physical = co + cs
    chunks = []
    end = padding = count = 0
    for uo, us, co, cs in sorted(rows):
        if uo < end or us <= 0 or uo + us > MAX_IMAGE:
            raise ValueError(f'chunk at {co}: overlapping or unsupported logical span [{uo}, {uo + us})')
        padding += uo - end
        if padding > len(b) or (not chunks and uo > min(row[2] for row in rows)):
            raise ValueError(f'chunk at {co}: logical offset {uo} leaves more space than the file supplies')
        size, blocks, at = lzo_chunk(b, co)
        if size != us:
            raise ValueError(f'the chunk at {co} holds {size} bytes, the chunk table says {us}')
        if at + sum(c for c, _ in blocks) != co + cs:
            raise ValueError(f'chunk at {co}: packed size differs from the chunk table ({cs} bytes)')
        count += len(blocks)
        if count > MAX_BLOCKS:
            raise ValueError(f'chunk at {co}: package exceeds the supported {MAX_BLOCKS} blocks')
        chunks.append((uo, us, blocks, at))
        end = uo + us
    return end, chunks


def decode_blocks(b, blocks, at):
    """The bytes of `blocks` ((packed, unpacked) sizes, from read_chunk) whose first starts at `at` in `b`, each
    block decoded to the length its table gives (lzo1x raises ValueError otherwise)."""
    out = bytearray()
    for c, u in blocks:
        out += lzo1x.decompress(b[at:at + c], u)
        at += c
    return out


def _decode(b, h):
    return _image(b, _layout(b, h))


def decode_prefix(b, h, end):
    """Read through the chunk holding the last byte before `end`, checking the layout without
    decoding the rest of a mapped file. The material index needs only the tables."""
    total, chunks = _layout(b, h)
    if not chunks[0][0] < end <= total:
        raise ValueError(f'the requested table end at {end} is outside the package chunks')
    needed = [row for row in chunks if row[0] < end]
    start, size, _, _ = needed[-1]
    return _image(b, (start + size, needed))


def _image(b, layout):
    total, chunks = layout
    out = bytearray(total)
    start = chunks[0][0]
    out[:start] = b[:start]
    for uo, us, blocks, at in chunks:
        out[uo:uo + us] = decode_blocks(b, blocks, at)
    return bytes(out)


def _folders():
    return [f for f in (os.environ.get(WORK_ENV), os.environ.get(KEEP_ENV)) if f]


def _disk_key(digest):
    # Older hints could describe a different file of the same length (F-1032). Leave
    # them to normal pruning without increasing the path length on Windows.
    return hashlib.sha256(b'unpacked-v2\0' + digest.encode('ascii')).hexdigest()


def _read_kept(key, total):
    for folder in _folders():
        path = os.path.join(folder, key + '.unpacked')
        try:
            with open(path, 'rb') as f:
                if os.fstat(f.fileno()).st_size != total:
                    continue
                data = f.read(total)
                if f.read(1):
                    continue
        except OSError:
            continue
        if len(data) == total:
            try:
                os.utime(path)          # read now: prune_kept drops the images read longest ago
            except OSError:
                pass
            return data
    return None


def _write_kept(folder, key, data):
    try:
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, key + '.unpacked')
        if os.path.isfile(path) and os.path.getsize(path) == len(data):
            return
        temp = tempfile.NamedTemporaryFile(dir=folder, suffix='.tmp', delete=False)
        try:
            with temp:
                temp.write(data)
            os.replace(temp.name, path)
        finally:
            with contextlib.suppress(OSError):
                os.unlink(temp.name)
    except OSError:
        pass                # a folder that can't be written only costs the next reader its decoding


def _decoded(b, decode, counter, *, pristine=False, digest=None):
    """(the decoded image, the summary) of package bytes `b`: from this process's memo, a kept image, or
    `decode(bytes, layout)` (counted under `counter`), kept in the memo and in the work folder. A package stored
    uncompressed is its own image."""
    import time
    h = upkinfo.summary(b)
    if not h['chunks']:
        return b, h
    key = digest or hashlib.sha256(b).hexdigest()
    cached = _MEMO.get(key)
    if cached is not None and (not pristine or cached[1]):
        _MEMO.move_to_end(key)
        STATS['memo'] += 1
        return cached[0], h
    layout = _layout(b, h)
    data = None if pristine else _read_kept(_disk_key(key), layout[0])
    # A pristine read decodes every block or reuses only previously proven ones.
    proven = data is None and (pristine or decode is _image)
    if data is not None:
        STATS['disk'] += 1
    else:
        t = time.perf_counter()
        data = decode(b, layout)
        STATS[counter] += 1
        STATS['seconds'] += time.perf_counter() - t
        if os.environ.get(WORK_ENV):
            _write_kept(os.environ[WORK_ENV], _disk_key(key), data)
    _MEMO[key] = data, proven
    while len(_MEMO) > MEMO_SIZE:
        _MEMO.popitem(last=False)
    return data, h


def decompress_bytes(b, *, pristine=False):
    """Decode a snapshot. For a writer reusing unchanged blocks in verification, `pristine` requires
    blocks decoded from these bytes. A disk image is checked only by length. An image that
    might have inherited any such blocks is decoded again."""
    return _decoded(bytes(b), _image, 'decoded', pristine=pristine)


def decompress_pkg(path):
    with open(path, 'rb') as f:
        b = f.read()
    return decompress_bytes(b)


def _warm_one(path):
    try:
        decompress_pkg(path)
    finally:
        _MEMO.clear()  # the next donor is a different package


def in_work(digest):
    """An existing hint needs no new worker. Its reader still checks the image."""
    folder = os.environ.get(WORK_ENV)
    return bool(folder and len(digest) == 64 and all(c in '0123456789abcdef' for c in digest)
                and os.path.isfile(os.path.join(folder, _disk_key(digest) + '.unpacked')))


def predecode(paths):
    with warming(paths):
        pass


@contextlib.contextmanager
def warming(paths):
    """Warm a Build's temporary images from independent donor files.

    A hint only. The ordinary reader checks the file and its digest again and
    reports all errors in edit order. No decoded packages cross the process pipe.
    """
    if not os.environ.get(WORK_ENV) or len(paths) < 3 or (os.cpu_count() or 1) < 4:
        yield
        return
    from concurrent.futures import ProcessPoolExecutor
    from concurrent.futures.process import BrokenProcessPool
    import multiprocessing
    with contextlib.ExitStack() as stack:
        try:
            jobs = min(5, os.cpu_count() // 2, len(paths))
            pool = stack.enter_context(ProcessPoolExecutor(jobs, mp_context=multiprocessing.get_context('spawn')))
            for path in paths:
                pool.submit(_warm_one, path)
        except (BrokenProcessPool, OSError):
            pass  # hints only, including a failed decode: the reader retries
        yield


def blocks_of(raw, h):
    """{logical offset: (unpacked size, physical offset, packed size)} of every block of the compressed package `raw`
    (its summary `h`), each chunk read by read_chunk."""
    out = {}
    if not h['chunks']:
        return out
    for uo, _, blocks, at in _layout(raw, h)[1]:
        for c, u in blocks:
            out[uo] = (u, at, c)
            uo += u
            at += c
    return out


def decode_written(b, h, raw, src_h, full):
    """The image of the package `b` (its summary `h`) written from the package `raw` (`src_h`, decoded as `full`),
    as _decode gives it: a block of `b` whose packed bytes are those of `raw`'s block at the same logical offset and
    of the same unpacked size is taken from `full` (the decode of the same bytes); every other block is decoded. Each
    chunk is read as _decode reads it (read_chunk; its size against the chunk table's). Returns (the image, blocks
    taken, blocks decoded)."""
    return _written_image(b, _layout(b, h), raw, src_h, full)


def _written_image(b, layout, raw, src_h, full):
    source = blocks_of(raw, src_h)
    total, chunks = layout
    out = bytearray(total)
    start = chunks[0][0]
    out[:start] = b[:start]
    taken = decoded = 0
    for uo, _, blocks, at in chunks:
        for c, u in blocks:
            s = source.get(uo)
            if (s is not None and s[0] == u and s[2] == c and uo + u <= len(full)
                    and b[at:at + c] == raw[s[1]:s[1] + c]):
                out[uo:uo + u] = full[uo:uo + u]
                taken += 1
            else:
                out[uo:uo + u] = lzo1x.decompress(b[at:at + c], u)
                decoded += 1
            uo += u
            at += c
    return bytes(out), taken, decoded


def decompress_written(path, raw, src_h, full, *, pristine=False):
    """decompress_pkg of the package at `path`, written from the package whose compressed bytes are `raw` (its summary
    `src_h`, its decoded image `full`: package_grow.Grower's source): the blocks `path` keeps from `raw` are taken
    from `full` and only the others are decoded (decode_written), the same bytes as a whole decode in a fraction of
    its time (a grown map keeps all but the blocks its edits touch). The image is kept in the memo and the work
    folder under the file's hash, as decompress_pkg keeps it, so the next reader of the file decodes nothing.
    With `pristine`, the caller must supply a proven source image and this read also skips unproven caches."""
    with open(path, 'rb') as f:
        b = f.read()
    return _decoded(b, lambda data, layout: _written_image(data, layout, raw, src_h, full)[0], 'written',
                    pristine=pristine)


class SourceChanged(ValueError):
    """The Build selected a different version of this package."""


def keep(path, folder, *, expected_digest=None):
    """Check and decode the same snapshot, even if another process replaces the package during decoding."""
    with open(path, 'rb') as f:
        snapshot = f.read()
    digest = hashlib.sha256(snapshot).hexdigest()
    if expected_digest is not None and digest != expected_digest:
        raise SourceChanged('The map package changed after it was selected. Prepare the map again before building.')
    data, h = _decoded(snapshot, _image, 'decoded', digest=digest)
    if h['chunks']:
        _write_kept(folder, _disk_key(digest), data)
        prune_kept(folder)


def prune_kept(folder, keep_files=KEEP_FILES):
    """Leave the `keep_files` images of `folder` read most recently."""
    try:
        files = sorted((os.path.join(folder, n) for n in os.listdir(folder) if n.endswith('.unpacked')),
                       key=os.path.getmtime, reverse=True)
        for old in files[keep_files:]:
            os.remove(old)
    except OSError:
        pass


if __name__ == '__main__':
    data, h = decompress_pkg(sys.argv[1])
    open(sys.argv[2], 'wb').write(data)
    print('ok', len(data))
