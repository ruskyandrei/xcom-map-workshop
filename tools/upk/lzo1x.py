"""LZO1X, the game's block compression, in plain Python: `decompress` (safe variant semantics, enough for UE3 blocks)
and `compress` (one block in, one LZO1X stream out; F-266), one home for the format read and written.

The default compressor is greedy and makes one pass, with a dictionary of the last place each four-byte sequence was seen and
the LZO library's fast compressor's skip-ahead through data that does not match (each step one byte longer for every
32 bytes since the last match). It writes the forms the library's own compressors write and no other:
- literal runs: the first as one byte 17 + n (n up to 238), later ones of 1 to 3 bytes in the low two bits of the match
  before them, longer ones as their own instruction;
- matches of 4 bytes or more as M2 (up to 8 bytes, up to 2,048 back), M3 (any length, up to 16,384 back) and M4 (any
  length, 16,385 to 49,151 back); never the two- and three-byte special matches that may follow a literal run;
- the end marker as the library's (17, 0, 0).
The compact search also uses ordinary M2 matches of three bytes within 2,048 bytes. Both searches use the
same instruction writer. It keeps the library's end-of-block rule on purpose, though `decompress` does not need it: no match starts in the
block's last 13 bytes or reaches into them, so every stream ends with a literal run (the library's fast decoder copies
in four-byte steps and relies on it). A block of 13 bytes or fewer is one literal run.
"""

TAIL = 13                   # the block's last bytes, always literal (the library's M2_MAX_LEN + 5)
MIN_MATCH = 4               # the dictionary's sequences
M2_MAX_LEN, M2_MAX_OFFSET = 8, 0x0800
M3_MAX_LEN, M3_MAX_OFFSET = 33, 0x4000
M4_MAX_LEN, M4_MAX_OFFSET = 9, 0xBFFF
SKIP = 5                    # the skip-ahead: one more byte a step for every 2 ** SKIP literal bytes (lzo1x_1's)
END = b'\x11\x00\x00'


def _length(out, length):
    """An instruction's length past what its first byte holds: a zero byte for each 255, then the rest (1 to 255)."""
    zeros = (length - 1) // 255
    if zeros:
        out += bytes(zeros)
    out.append(length - 255 * zeros)


def _literals(out, run, first):
    """A literal run after the stream's last instruction (`first`: none yet)."""
    t = len(run)
    if first and t <= 238:
        out.append(17 + t)
    elif t <= 3:
        out[-2] |= t                # the match before it says how many follow it
    elif t <= 18:
        out.append(t - 3)
    else:
        out.append(0)
        _length(out, t - 18)
    out += run


def _match(out, dist, length):
    if length <= M2_MAX_LEN and dist <= M2_MAX_OFFSET:
        d = dist - 1
        out.append(((length - 1) << 5) | ((d & 7) << 2))
        out.append(d >> 3)
        return
    if dist <= M3_MAX_OFFSET:
        d = dist - 1
        if length <= M3_MAX_LEN:
            out.append(32 | (length - 2))
        else:
            out.append(32)
            _length(out, length - M3_MAX_LEN)
    else:
        d = dist - M3_MAX_OFFSET
        if length <= M4_MAX_LEN:
            out.append(16 | ((d >> 11) & 8) | (length - 2))
        else:
            out.append(16 | ((d >> 11) & 8))
            _length(out, length - M4_MAX_LEN)
    out.append((d << 2) & 0xFF)
    out.append((d >> 6) & 0xFF)


def _common(data, a, b, most):
    """How many bytes from `a` and `b` on are the same, up to `most`: slices of doubling length compared, then the
    last one halved down to the first that differs."""
    done, step = 0, 8
    while done < most:
        size = min(step, most - done)
        if data[a + done:a + done + size] == data[b + done:b + done + size]:
            done += size
            step <<= 1
            continue
        while size > 1:
            half = size >> 1
            if data[a + done:a + done + half] == data[b + done:b + done + half]:
                done += half
                size -= half
            else:
                size = half
        return done
    return done


def _match_length(data, at, ip, limit):
    """Extend a known four-byte match without entering the literal tail."""
    most = limit - ip
    if most >= 8 and data[at + 4:at + 8] == data[ip + 4:ip + 8]:
        return 8 + _common(data, at + 8, ip + 8, most - 8)
    length = MIN_MATCH
    while length < most and data[at + length] == data[ip + length]:
        length += 1
    return length


def compress_compact(data):
    """Search every literal position, including inside recently matched runs. Final packages only."""
    data = bytes(data)
    if not data:
        raise ValueError('empty block')
    out = bytearray()
    short, long = {}, {}
    start = ip = 0
    limit = len(data) - TAIL
    while ip + 3 <= limit:
        three, four = data[ip:ip + 3], data[ip:ip + 4]
        near, at = short.get(three), long.get(four)
        short[three] = long[four] = ip
        if at is not None and ip - at <= M4_MAX_OFFSET and ip + 4 <= limit:
            length = _match_length(data, at, ip, limit)
        elif near is not None and ip - near <= M2_MAX_OFFSET:
            at, length = near, 3
        else:
            ip += 1
            continue
        # Defer a short match when one more literal buys a longer match at the next position.
        if length <= 6 and ip + length + 1 < limit:
            other = long.get(data[ip + 1:ip + 5])
            if other is not None and ip + 1 - other <= M4_MAX_OFFSET and (
                    data[ip + 1:ip + length + 2] == data[other:other + length + 1]):
                ip += 1
                continue
        if ip > start:
            _literals(out, data[start:ip], start == 0)
        _match(out, ip - at, length)
        for k in range(max(ip + 1, ip + length - M2_MAX_LEN), ip + length):
            short[data[k:k + 3]] = long[data[k:k + 4]] = k
        ip += length
        start = ip
    _literals(out, data[start:], start == 0)
    return bytes(out) + END


def compress(data):
    """`data` (one block, not empty) as an LZO1X stream that `decompress` gives back (see the module notes)."""
    data = bytes(data)
    n = len(data)
    if not n:
        raise ValueError('empty block')
    out = bytearray()
    limit = n - TAIL                # no match starts at or reaches past this
    seen = {}
    get = seen.get                  # (the loop runs once a byte where nothing matches: kept short)
    first, ii, ip = True, 0, 1
    stop = limit - MIN_MATCH
    while ip <= stop:
        key = data[ip:ip + MIN_MATCH]
        at = get(key)
        seen[key] = ip
        if at is None or ip - at > M4_MAX_OFFSET:
            ip += 1 + ((ip - ii) >> SKIP)
            continue
        length = _match_length(data, at, ip, limit)
        if ip > ii:
            _literals(out, data[ii:ip], first)
        _match(out, ip - at, length)
        first = False
        ip += length
        ii = ip
    _literals(out, data[ii:], first)
    out += END
    return bytes(out)


def decompress(src, out_len=None):
    """The block `src` decoded. ValueError (never IndexError) for a block cut short or a match before its start, and,
    given `out_len`, for output of another length: a damaged package fails as the readers' guards expect (review
    finding 50)."""
    try:
        out = _decompress(src, out_len)
    except IndexError:
        raise ValueError('LZO block cut short (%d bytes)' % len(src)) from None
    if out_len is not None and len(out) != out_len:
        raise ValueError('LZO block gives %d bytes, not %d' % (len(out), out_len))
    return out


def _overrun(end, expected):
    return ValueError('LZO block gives at least %d bytes, not %d' % (end, expected))


def _decompress(src, expected):
    dst = bytearray()
    ip = 0
    t = src[ip]
    state = 0
    if t > 17:
        ip += 1
        t -= 17
        if expected is not None and t > expected:
            raise _overrun(t, expected)
        dst += src[ip:ip+t]; ip += t
        state = 4 if t >= 4 else t
        # fall into main loop with the state set
    else:
        state = 0
    while True:
        t = src[ip]; ip += 1
        if t < 16:
            if state == 0:
                # literal run
                if t == 0:
                    while src[ip] == 0:
                        t += 255; ip += 1
                    t += 15 + src[ip]; ip += 1
                t += 3
                if expected is not None and len(dst) + t > expected:
                    raise _overrun(len(dst) + t, expected)
                dst += src[ip:ip+t]; ip += t
                state = 4
                continue
            elif state < 4:
                # short match, 2 bytes
                dist = (t >> 2) + (src[ip] << 2) + 1; ip += 1
                length = 2
                s = t & 3
            else:
                dist = (t >> 2) + (src[ip] << 2) + 2049; ip += 1
                length = 3
                s = t & 3
        elif t >= 64:
            dist = ((t >> 2) & 7) + (src[ip] << 3) + 1; ip += 1
            length = (t >> 5) + 1
            s = t & 3
        elif t >= 32:
            length = t & 31
            if length == 0:
                while src[ip] == 0:
                    length += 255; ip += 1
                length += 31 + src[ip]; ip += 1
            length += 2
            v = src[ip] | (src[ip+1] << 8); ip += 2
            dist = (v >> 2) + 1
            s = v & 3
        else:  # 16..31
            length = t & 7
            if length == 0:
                while src[ip] == 0:
                    length += 255; ip += 1
                length += 7 + src[ip]; ip += 1
            length += 2
            v = src[ip] | (src[ip+1] << 8); ip += 2
            dist = ((t & 8) << 11) + (v >> 2)
            if dist == 0:
                break  # end of stream
            dist += 16384
            s = v & 3
        # All match instructions end here. Copy one slice, repeating
        # the last dist bytes when the match overlaps its own output.
        pos = len(dst)
        start = pos - dist
        if start < 0:
            raise ValueError('lookbehind overrun')
        # Check the entire instruction, including its trailing literals, before multiplying
        # a byte string by a match length supplied by the stream.
        if expected is not None and pos + length + s > expected:
            raise _overrun(pos + length + s, expected)
        if dist >= length:
            dst += dst[start:start + length]
        elif dist == 1:
            dst += dst[start:] * length
        else:
            dst += (dst[start:] * (length // dist + 1))[:length]
        if s:
            dst += src[ip:ip+s]; ip += s
        state = s
    return bytes(dst)
