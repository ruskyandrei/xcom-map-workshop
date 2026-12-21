"""Fixed-size edits of a compressed v845 package at uncompressed (logical) offsets, in any chunk.

Generalises seed_tiles.py's method: only the 128 KB blocks an edit touches are re-encoded (as literal LZO1X runs),
so every logical offset in the package stays the same. A re-encoded block is larger than the original, so its chunk
grows; later chunks move in the file and the summary's chunk table gets their new physical offsets and sizes.
Nothing else in the summary holds a physical offset. The result is decoded again and compared with the intended
bytes before the function returns.

Refuses: overlapping or empty edits, edits outside the compressed chunks (the uncompressed header is not edited),
packages whose chunks are not contiguous or do not end the file, and writing over the input. The game reads a map
whose middle chunks were re-encoded and whose later chunks moved (EXP-17's C0); every Build writes its fixed-size
edits this way, and the tile seeds, link moves and actor bakes of the patch path (seed_tiles.py, world_links.py,
bake_actor.py) are edit lists given to it.

A package stored uncompressed (DLC2_3_Furies.upk as Long War Rebalance ships it) is first put in the layout of the
compressed cooked maps (compressed_layout: the same logical bytes in literal-LZO chunks), so what is written from it
is compressed like every other map.

The literal blocks the edits leave are compressed in a last pass (compress_written, lzo1x.compress; F-266): the
Build runs it on every package it writes, as its last stage.

  python package_edit.py <in.upk> <out.upk> --noop <logical offset> <length>
  python package_edit.py <in.upk> <out.upk> --compress [--unread]
"""
import argparse
import bisect
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decomp  # noqa: E402
import lzo1x  # noqa: E402
import upkinfo  # noqa: E402

CHUNK_TAG = decomp.CHUNK_TAG
STORE_COMPRESSED = 0x02000000   # PKG_StoreCompressed, in the summary's package flags
COMPRESS_LZO = 2                # the summary's compression flags, as the cooked maps have them
WORK_BATCH = 96                 # bound outstanding blocks sent to workers (12 MiB at the cooked block size)
BLOCK_SIZE = 1 << 17            # the cooked maps' block size (128 KB)
CHUNK_UNCOMPRESSED = 1 << 20    # a chunk holds up to this much, unless one item is bigger (the maps' run 0.2-4 MB)


def lzo_literals(data):
    """A valid LZO1X stream holding data as one literal run, then the end marker."""
    n = len(data)
    if n == 0:
        raise ValueError('empty block')
    if n <= 238:
        return bytes([17 + n]) + data + b'\x11\x00\x00'
    rest = n - 3 - 15
    k = (rest - 1) // 255
    r = rest - 255 * k
    return bytes([0]) + bytes(k) + bytes([r]) + data + b'\x11\x00\x00'


def chunk_table_offset(raw, chunks):
    """Physical offset of the summary's compressed-chunk count, checked against the parsed entries."""
    r = upkinfo.R(raw)
    r.u32(); r.u16(); r.u16(); r.u32(); r.fstr(); r.u32()
    for _ in range(11):
        r.u32()  # name, export, import counts/offsets; depends, guids, thumbnails
    r.o += 16
    gc = r.u32()
    r.o += 12 * gc
    r.u32(); r.u32(); r.u32()  # engine, cooker, compression flags
    t = r.o
    n = struct.unpack_from('<I', raw, t)[0]
    if n != len(chunks) or any(struct.unpack_from('<IIII', raw, t + 4 + 16 * i) != tuple(c)
                               for i, c in enumerate(chunks)):
        raise ValueError('chunk table not where expected')
    return t


def chunk_cuts(starts, total, limit=CHUNK_UNCOMPRESSED):
    """Where to cut `total` bytes of items (beginning at `starts`) into chunks of up to `limit`, cutting only at an
    item's start; an item bigger than `limit` gets a chunk to itself. Returns [(start, end)]. The game's loader can't
    serve a read that crosses a chunk boundary, and hangs (EXP-20 run 4, findings register T-14)."""
    bounds = sorted(set([0] + [s for s in starts if 0 < s < total])) + [total]
    cuts = [0]
    for k in range(1, len(bounds) - 1):
        if bounds[k + 1] - cuts[-1] > limit:
            cuts.append(bounds[k])
    cuts.append(total)
    return [(a, b) for a, b in zip(cuts, cuts[1:]) if b > a]


def literal_chunk(part, bsz=BLOCK_SIZE):
    """A compressed chunk's bytes (header, block table, blocks) holding `part` as literal-LZO blocks of `bsz`, each
    decoded again and compared."""
    blocks = [part[k:k + bsz] for k in range(0, len(part), bsz)]
    enc = [lzo_literals(b) for b in blocks]
    for e, b in zip(enc, blocks):
        if lzo1x.decompress(e, len(b)) != b:
            raise ValueError('literal LZO round trip failed')
    body = struct.pack('<IIII', CHUNK_TAG, bsz, sum(map(len, enc)), len(part))
    return body + b''.join(struct.pack('<II', len(e), len(b)) for e, b in zip(enc, blocks)) + b''.join(enc)


def compressed_layout(raw):
    """An uncompressed package (`raw`) in the layout of the compressed cooked maps, as literal-LZO blocks: the same
    logical bytes, every offset in the summary and the tables kept. As the cooked maps have it, the summary stays
    uncompressed with a chunk table added (so its physical size grows by 16 bytes a chunk, and logical offsets don't
    change), the first chunk holds the header's tables whole, from the end of the summary to the header size, and the
    export data follows in chunks of up to CHUNK_UNCOMPRESSED cut only where an export's data starts. The package
    flags get PKG_StoreCompressed and the compression flags LZO. A compressed package is returned as it is."""
    h = upkinfo.summary(raw)
    if h['chunks']:
        return raw
    table = chunk_table_offset(raw, [])
    r = upkinfo.R(raw)
    r.u32(); r.u16(); r.u16(); r.u32(); r.fstr()
    flags_at = r.o
    flags = struct.unpack_from('<I', raw, flags_at)[0]
    if hex(flags) != h['flags']:
        raise ValueError('package flags not where expected')
    start = min(v for v in (h['nameoff'], h['impoff'], h['expoff'], h['dependsoff']) if v)
    header_end = h['headersize']
    _, _, exps = upkinfo.tables(raw, h)
    data = sorted(e['off'] for e in exps if e['size'])
    if not table + 4 <= start < header_end <= len(raw) or (data and data[0] < header_end):
        raise ValueError('the summary, the tables and the export data are not laid out as in a cooked map')
    cuts = [(start, header_end)] + [(header_end + a, header_end + b) for a, b in
                                    chunk_cuts([o - header_end for o in data], len(raw) - header_end)]
    bodies = [literal_chunk(raw[a:b]) for a, b in cuts]
    head = bytearray(raw[:table])
    struct.pack_into('<I', head, flags_at, flags | STORE_COMPRESSED)
    struct.pack_into('<I', head, table - 4, COMPRESS_LZO)
    after = raw[table + 4:start]
    co = len(head) + 4 + 16 * len(cuts) + len(after)
    entries = struct.pack('<I', len(cuts))
    for (a, b), body in zip(cuts, bodies):
        entries += struct.pack('<IIII', a, b - a, co, len(body))
        co += len(body)
    out = bytes(head) + entries + after + b''.join(bodies)
    h2 = upkinfo.summary(out)
    if decomp._decode(out, h2)[start:] != raw[start:] or {k: v for k, v in h2.items() if k not in (
            'chunks', 'flags', 'compflags')} != {k: v for k, v in h.items() if k not in ('chunks', 'flags', 'compflags')}:
        raise ValueError('the compressed layout does not decode to the package')
    return out


def package_bytes(src):
    """The bytes of the package at `src`, compressed: one stored uncompressed in the compressed layout
    (compressed_layout)."""
    with open(src, 'rb') as f:
        return compressed_layout(f.read())


def check_layout(raw, chunks):
    if not chunks:
        raise ValueError('package is not compressed; put it in the compressed layout first (compressed_layout)')
    for i in range(len(chunks) - 1):
        uo, us, co, cs = chunks[i]
        if chunks[i + 1][0] != uo + us or chunks[i + 1][2] != co + cs:
            raise ValueError(f'chunks {i} and {i + 1} are not contiguous')
    uo, us, co, cs = chunks[-1]
    if co + cs != len(raw):
        raise ValueError('data follows the last chunk; this tool cannot move it')


read_chunk = decomp.read_chunk     # the one checked reader of a chunk header (review finding 52)


def overlapping(edits, starts, offset, size):
    """The offset of the edit of `edits` ({offset: bytes}, none empty, none overlapping another; `starts` their offsets
    in order) that meets [offset, offset + size), or None. Only the edit before and the one at or after can: one further
    on meets it only where the one at or after does (review finding 43: a scan of every edit went quadratic)."""
    i = bisect.bisect_left(starts, offset)
    for o in starts[max(0, i - 1):i + 1]:
        if o < offset + size and offset < o + len(edits[o]):
            return o
    return None


def normalise_edits(edits, lo, hi):
    out = sorted((int(off), bytes(data)) for off, data in edits)
    end = None
    for off, data in out:
        if not data:
            raise ValueError(f'empty edit at {off}')
        if off < lo or off + len(data) > hi:
            raise ValueError(f'edit at {off} (+{len(data)}) is outside the compressed chunks [{lo}, {hi})')
        if end is not None and off < end:
            raise ValueError(f'edit at {off} overlaps the previous edit')
        end = off + len(data)
    return out


def write_edited(src, dst, edits, force=False, verify=True, raw=None):
    """Write dst: src with each (logical offset, bytes) in edits written over the same number of bytes.

    With force, every block an edit overlaps is re-encoded even if its bytes did not change (a no-op edit then still
    exercises the re-encode and the chunk moves). Returns a report dict: chunks and blocks re-encoded, bytes changed
    and the file-size change. `verify` False leaves out the check that dst decodes to the intended bytes: for a
    caller that writes a further file from dst and checks that one whole (package_grow.py). `raw` is src's bytes as
    package_bytes gives them, when the caller has them already. An uncompressed src is written compressed: its file-size
    change is the compressed layout's."""
    if os.path.abspath(src) == os.path.abspath(dst):
        raise ValueError('refusing to overwrite the input')
    # The blocks used for verification and the expected bytes must come from the same snapshot.
    # compressed_layout checks a flat package against the new chunks from their first logical byte.
    with open(src, 'rb') as f:
        stored = f.read()
    if raw is None or verify:
        packed = compressed_layout(stored)
        if raw is not None and raw != packed:
            raise ValueError('the supplied package bytes differ from the source')
        raw = packed
    h = upkinfo.summary(raw)
    chunks = h['chunks']
    check_layout(raw, chunks)
    table = chunk_table_offset(raw, chunks)
    full, _ = decomp.decompress_bytes(stored, pristine=verify)
    lo, hi = chunks[0][0], chunks[-1][0] + chunks[-1][1]
    edits = normalise_edits(edits, lo, hi)

    starts, ends = [off for off, _ in edits], [off + len(data) for off, data in edits]

    def touches(a, b):
        """Whether an edit meets [a, b): the first edit ending after a, the edits being in order and apart."""
        k = bisect.bisect_right(ends, a)
        return k < len(starts) and starts[k] < b

    expect = bytearray(full)
    changed_bytes = 0
    for off, data in edits:
        changed_bytes += sum(a != b for a, b in zip(full[off:off + len(data)], data))
        expect[off:off + len(data)] = data

    out_chunks, new_entries, report_chunks, reencoded = [], [], [], 0
    co_new = chunks[0][2]
    for i, (uo, us, co, cs) in enumerate(chunks):
        touched = touches(uo, uo + us)
        if not touched:
            out_chunks.append(raw[co:co + cs])
            new_entries.append((uo, us, co_new, cs))
            co_new += cs
            continue
        tag, bsz, usum, blocks, p = read_chunk(raw, co)
        if usum != us:
            raise ValueError(f'chunk {i}: header size {usum} != table size {us}')
        new_blocks, payload, pos = [], [], uo
        for k, (c, u) in enumerate(blocks):
            old = raw[p:p + c]
            p += c
            part = bytes(expect[pos:pos + u])
            hit = touches(pos, pos + u)
            if part == full[pos:pos + u] and not (force and hit):
                enc = old
            else:
                enc = lzo_literals(part)
                if lzo1x.decompress(enc, u) != part:
                    raise ValueError(f'literal LZO round trip failed in chunk {i} block {k}')
                reencoded += 1
            new_blocks.append((len(enc), u))
            payload.append(enc)
            pos += u
        body = struct.pack('<IIII', tag, bsz, sum(c for c, _ in new_blocks), usum)
        body += b''.join(struct.pack('<II', c, u) for c, u in new_blocks) + b''.join(payload)
        out_chunks.append(body)
        new_entries.append((uo, us, co_new, len(body)))
        report_chunks.append(dict(index=i, logicalOffset=uo, oldSize=cs, newSize=len(body)))
        co_new += len(body)

    head = bytearray(raw[:chunks[0][2]])
    for i, entry in enumerate(new_entries):
        struct.pack_into('<IIII', head, table + 4 + 16 * i, *entry)
    out = bytes(head) + b''.join(out_chunks)
    with open(dst, 'wb') as f:
        f.write(out)

    report = dict(edits=len(edits), bytesChanged=changed_bytes, chunksReencoded=report_chunks,
                  blocksReencoded=reencoded, sizeChange=len(out) - len(raw))
    if not verify:
        return report
    # Read back the destination, decoding every block that differs from its pristine source.
    full2, h2 = decomp.decompress_written(dst, raw, h, full, pristine=True)
    if full2[lo:] != bytes(expect[lo:]) or len(full2) != len(expect):
        raise ValueError('verification failed: the written package does not decode to the intended bytes')
    if [tuple(c) for c in h2['chunks']] != new_entries:
        raise ValueError('verification failed: chunk table differs from the planned one')
    h_old = {k: v for k, v in h.items() if k != 'chunks'}
    h_new = {k: v for k, v in h2.items() if k != 'chunks'}
    if h_old != h_new:
        raise ValueError('verification failed: summary fields other than the chunk table changed')
    with open(dst, 'rb') as f:
        written = f.read(chunks[0][2])
    if written[:table] != raw[:table] or written[table + 4 + 16 * len(chunks):] != \
            raw[table + 4 + 16 * len(chunks):chunks[0][2]]:
        raise ValueError('verification failed: header bytes outside the chunk table changed')
    return report


def _met(edits, starts, a, b):
    """The edits of `edits` ([(offset, bytes)] in order and apart; `starts` their offsets) that meet [a, b)."""
    k = max(0, bisect.bisect_right(starts, a) - 1)
    out = []
    while k < len(edits) and edits[k][0] < b:
        off, data = edits[k]
        if off + len(data) > a:
            out.append((off, data))
        k += 1
    return out


def _compress_blocks(parts, parallel, encoder=None, *, total=None):
    """Encode changed blocks independently, preserving their source order.

    Only a Build asks for workers. Small packages (including most intros) take
    less time to encode locally than starting another interpreter would take.
    """
    encoder = encoder or lzo1x.compress
    size = sum(map(len, parts)) if total is None else total
    if parallel and size >= 2 << 20 and (os.cpu_count() or 1) >= 4:
        from concurrent.futures import ProcessPoolExecutor
        from concurrent.futures.process import BrokenProcessPool
        import multiprocessing
        try:
            jobs = min(6, os.cpu_count() // 2, len(parts))
            with ProcessPoolExecutor(jobs, mp_context=multiprocessing.get_context('spawn')) as pool:
                results = []
                for start in range(0, len(parts), WORK_BATCH):
                    batch = parts[start:start + WORK_BATCH]
                    if encoder is _compact_block:  # memory views are local to this process
                        batch = [(bytes(data), size) for data, size in batch]
                    results.extend(pool.map(encoder, batch, chunksize=2))
                return results
        except (BrokenProcessPool, OSError):
            pass  # resources unavailable, no package bytes written yet
    return list(map(encoder, parts))


def _changed_blocks(raw, chunks, edits):
    """Read each candidate once. Keep its source offset, replacement and unread byte count."""
    starts = [off for off, _ in edits]
    changed = {}
    found = 0
    for i, (pos, us, co, _) in enumerate(chunks):
        _, _, usum, blocks, p = read_chunk(raw, co)
        if usum != us:
            raise ValueError(f'chunk {i}: header size {usum} != table size {us}')
        for c, u in blocks:
            met = _met(edits, starts, pos, pos + u)
            found += c >= u
            if c >= u or met:
                part = lzo1x.decompress(raw[p:p + c], u)
                count = 0
                if met:
                    new = bytearray(part)
                    for off, data in met:
                        a, b = max(off, pos), min(off + len(data), pos + u)
                        new[a - pos:b - pos] = data[a - off:b - off]
                        count += b - a
                    if new != part:
                        part = bytes(new)
                    else:
                        count = 0
                if c >= u or count:
                    changed[pos] = part, count, c
            p += c
            pos += u
    return found, changed


def _compact_block(block):
    """Try another encoding of the exact block the ordinary final pass selected."""
    encoded, size = block
    if size > BLOCK_SIZE:
        return None  # bound the search to standard cooked blocks
    candidate = lzo1x.compress_compact(lzo1x.decompress(encoded, size))
    return candidate if len(candidate) < len(encoded) else None


def _compact_blocks(raw, h, selected, parallel):
    """Search each distinct payload once, even the already compressed blocks inherited from the game."""
    distinct = {}
    source = memoryview(raw)
    for pos, (size, at, count) in decomp.blocks_of(raw, h).items():
        encoded = selected[pos] if pos in selected else source[at:at + count]
        distinct.setdefault((encoded, size), []).append(pos)
    smaller = _compress_blocks(list(distinct), parallel, _compact_block, total=sum(size for _, size in distinct))
    saved = changed = 0
    for ((old, _), offsets), new in zip(distinct.items(), smaller):
        if new is not None:
            changed += len(offsets)
            saved += (len(old) - len(new)) * len(offsets)
            for pos in offsets:
                selected[pos] = new
    return dict(compact=True, savedBytes=saved, compactBlocks=changed)


def compress_written(src, dst, unread=None, parallel=False, compact=False):
    """dst: the package `src` with every literal block compressed (lzo1x.compress; F-266, the compressed builds plan).

    A block is literal when its packed size is not below its unpacked size: every block an edit re-encodes, and every
    block package_grow appends, is one literal run (lzo_literals). Each is decoded (a slice), compressed, and the
    smaller of the two encodings kept, so no block grows; a block of the game's own is copied as it is, byte for byte,
    and so are the summary and everything before the first chunk. Each chunk a block of changed is written again with
    its header and block table; the summary's chunk table gets every chunk's new physical offset and size. The chunks
    and their logical sizes stay, so no logical offset changes: no export, no table and no bulk record is touched. A
    package stored uncompressed is put in the compressed layout first (compressed_layout), as an edit of one is.

    dst is read back before this returns: its summary the same but for the chunk table, every block's place and size
    the source's, a copied block the source's bytes, and every block compressed here decoded and compared with the
    block it came from. So the whole package decodes to the source's image, with no decode of the game's blocks.

    `unread` (compress_package's): new values for bytes nothing reads ([(logical offset, bytes)], fixed-size, apart:
    the bytes no export or table covers and the lighting texels no record reads, as zeroes). A block they meet is
    written with them when that makes it smaller: a literal block nearly always, a block of the game's only when ours
    of it comes out smaller than the game's (else it keeps the game's bytes, and the unread bytes in it stay as they
    were). They change bytes nothing reads, so the package reads the same.

    With compact=True, try a denser search on the final bytes of each block, including game blocks.
    Only replace strictly smaller encodings. Check each replacement against the ordinary result's logical bytes.

    Nothing is written when nothing would change (no literal block, or none that compresses, in a package stored
    compressed). Refuses to write over its input. Returns {blocks: the literal blocks found, compressed: those now
    smaller, unread: the bytes of `unread` in the blocks written with them, before, after: the file's sizes, written,
    seconds}."""
    if os.path.abspath(src) == os.path.abspath(dst):
        raise ValueError('refusing to overwrite the input')
    started = time.perf_counter()
    with open(src, 'rb') as f:
        stored = f.read()
    raw = compressed_layout(stored)
    before, converted = len(stored), raw is not stored
    del stored
    h = upkinfo.summary(raw)
    chunks = h['chunks']
    check_layout(raw, chunks)
    table = chunk_table_offset(raw, chunks)
    edits = normalise_edits(unread or (), chunks[0][0], chunks[-1][0] + chunks[-1][1])
    found, candidates = _changed_blocks(raw, chunks, edits)
    encoded = iter(_compress_blocks([part for part, _, _ in candidates.values()], parallel))
    selected, plain = {}, {}
    written_unread = 0
    for pos, packed in zip(candidates, encoded):
        if len(packed) < candidates[pos][2]:
            selected[pos] = packed
            plain[pos], count, _ = candidates[pos]
            written_unread += count
    del candidates, encoded
    extra = _compact_blocks(raw, h, selected, parallel) if compact else {}
    result = dict(blocks=found, compressed=len(selected), unread=written_unread, before=before, **extra)
    if not selected and not converted:
        return dict(result, after=before, written=False, seconds=round(time.perf_counter() - started, 2))
    bodies, entries = [], []
    at = chunks[0][2]
    for uo, us, co, cs in chunks:
        tag, bsz, usum, blocks, p = read_chunk(raw, co)
        sizes, payload, pos, changed = [], [], uo, False
        for c, u in blocks:
            enc = raw[p:p + c]
            p += c
            if pos in selected:
                enc, changed = selected[pos], True
                plain.setdefault(pos, None)  # compare inherited blocks to the original input on read-back
            sizes.append((len(enc), u))
            payload.append(enc)
            pos += u
        if changed:
            body = struct.pack('<IIII', tag, bsz, sum(c for c, _ in sizes), usum)
            body += b''.join(struct.pack('<II', c, u) for c, u in sizes) + b''.join(payload)
        else:
            body = raw[co:co + cs]
        bodies.append(body)
        entries.append((uo, us, at, len(body)))
        at += len(body)
    head = bytearray(raw[:chunks[0][2]])
    for i, entry in enumerate(entries):
        struct.pack_into('<IIII', head, table + 4 + 16 * i, *entry)
    with open(dst, 'wb') as f:
        f.write(head)
        f.writelines(bodies)
    del bodies, selected
    with open(dst, 'rb') as f:
        out = f.read()
    check_compressed(raw, h, out, entries, plain)
    return dict(result, after=len(out), written=True, seconds=round(time.perf_counter() - started, 2))


def check_compressed(raw, h, out, entries, plain):
    """compress_written's read-back of `out`, written from the compressed package `raw` (its summary `h`): its chunk
    table `entries`, and every block the source's (the same packed bytes at the same logical place) but those of
    `plain` ({logical offset: the block's bytes}), which decode to their bytes. ValueError saying what differs."""
    h2 = upkinfo.summary(out)
    if [tuple(c) for c in h2['chunks']] != entries:
        raise ValueError('the compressed package\'s chunk table is not the one written')
    if {k: v for k, v in h2.items() if k != 'chunks'} != {k: v for k, v in h.items() if k != 'chunks'}:
        raise ValueError('the compressed package\'s summary differs beyond its chunk table')
    table, n = chunk_table_offset(raw, h['chunks']), len(entries)
    if out[:table] != raw[:table] or out[table + 4 + 16 * n:entries[0][2]] != raw[table + 4 + 16 * n:h['chunks'][0][2]]:
        raise ValueError('the compressed package\'s header differs beyond its chunk table')
    check_layout(out, h2['chunks'])
    before, after = decomp.blocks_of(raw, h), decomp.blocks_of(out, h2)
    if {k: v[0] for k, v in before.items()} != {k: v[0] for k, v in after.items()}:
        raise ValueError('the compressed package\'s blocks are not the source\'s places and sizes')
    for uo, (u, at, c) in after.items():
        _, sat, sc = before[uo]
        if uo in plain:
            expected = plain[uo] if plain[uo] is not None else lzo1x.decompress(raw[sat:sat + sc], u)
            if lzo1x.decompress(out[at:at + c], u) != expected:
                raise ValueError(f'the block at {uo} does not decode to its bytes after compression')
        else:
            if out[at:at + c] != raw[sat:sat + sc]:
                raise ValueError(f'the block at {uo} was to be copied as it is and differs')


def unread_spans(full, h):
    """[(start, end)] of the package's logical bytes `full` (its summary `h`), from where its chunks start, that
    nothing reads: no export's data and no table in use covers them (upkinfo.table_spans: the name, import, export and
    depends tables the summary points at). The game's own maps have none; a built map holds old tables and old copies
    of objects a stage wrote again (F-274). None, with nothing zeroed, for a package with tables this does not read
    (import or export GUIDs, a thumbnail table: the cooked maps have none). ValueError for an export or a table that
    lies outside the package."""
    if h['impguids'] or h['expguids'] or h['thumboff']:
        return None
    if h['chunks']:
        lo = h['chunks'][0][0]
    else:       # stored uncompressed: where its first chunk will start (compressed_layout)
        lo = min(v for v in (h['nameoff'], h['impoff'], h['expoff'], h['dependsoff']) if v)
    _, _, exports = upkinfo.tables(full, h)
    taken = sorted(list(upkinfo.table_spans(full, h).values())
                   + [(e['off'], e['off'] + e['size']) for e in exports if e['size']])
    out, at = [], lo
    for a, b in taken:
        if a < lo or b > len(full):
            raise ValueError(f'an export or a table at {a} (+{b - a}) lies outside the package\'s data')
        if a > at:
            out.append((at, a))
        at = max(at, b)
    if at < len(full):
        out.append((at, len(full)))
    return out


def compress_package(src, dst, texels=(), parallel=False, compact=False):
    """The Build's last pass on one package (F-266, F-274): every literal block compressed, with the bytes nothing
    reads set to zero first (compress_written's `unread`): the bytes no export or table covers (unread_spans) and
    `texels`, the lighting texels no record reads as tools/bake/unread_texels.py gives them ([(offset, bytes)]).
    Zeroes compress to almost nothing, and nothing moves. A package whose unread bytes can't be read is compressed with
    them as they are, and says why. Returns compress_written's dict with `zeroable` (the bytes no export or table
    covers) and `unreadNote` where they were left."""
    full, h = decomp.decompress_pkg(src)
    note = None
    try:
        spans = unread_spans(full, h)
    except (ValueError, struct.error) as error:
        spans, note = None, f'its tables could not be read ({error})'
    if spans is None and note is None:
        note = 'it has import or export GUIDs or a thumbnail table, which this does not read'
    del full  # the writer reads its own snapshot and verifies it after compression
    edits = [(a, bytes(b - a)) for a, b in spans or ()] + list(texels)
    done = compress_written(src, dst, unread=edits, parallel=parallel, compact=compact)
    return dict(done, zeroable=sum(b - a for a, b in spans or ()), **({'unreadNote': note} if note else {}))


def main():
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('src')
    a.add_argument('dst')
    how = a.add_mutually_exclusive_group(required=True)
    how.add_argument('--noop', nargs=2, type=int, metavar=('OFFSET', 'LENGTH'),
                     help='rewrite LENGTH bytes at logical OFFSET with their own value (forces a re-encode)')
    how.add_argument('--compress', action='store_true', help='compress every literal block (compress_written)')
    a.add_argument('--unread', action='store_true',
                   help='with --compress: the bytes nothing reads set to zero first, as the Build does (compress_package)')
    args = a.parse_args()
    if args.compress:
        print(compress_package(args.src, args.dst) if args.unread else compress_written(args.src, args.dst))
        return
    off, length = args.noop
    full, _ = decomp.decompress_pkg(args.src)
    report = write_edited(args.src, args.dst, [(off, full[off:off + length])], force=True)
    print(report)


if __name__ == '__main__':
    main()
