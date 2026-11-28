"""Long War Rebalance map pack cards (LWRMapPack_<nnnn>.upk), as LWR 3.00.00 betas 15 to 17 read them: the writer and
the reader, on the lines of pack_lines.py. The map pack export writes no card any more (LWR 3.00.00 beta 18 and later
read a pack's folder and its XComLWRMapPacks.ini); kept only while the lab's pack tool still writes one, until stage B4
of the fixes batch plan.

The card is a small uncompressed package (version 845, licensee 0): seven names first, two imports (the package
XComMutator and the class LWRMapPackCard in it), one export, an empty depends entry, then the export's data: int32 0
and tagged properties (PackName, Format, Maps, Pictures, LZArray and, when the card has such a line, MapInfo), every
field of every line written, each value that is a name stored split as the engine keeps it.

  card(pack_name, maps, pictures, zones, info=...)    -> the card file's bytes
  from_lines(pack_name, lines)          the same from ini text lines (other lines are passed over) -> (bytes, warnings)
  read(data)                            a card file's bytes -> dict(PackName, Format, Maps, Pictures, LZArray, MapInfo)

  python tools/upk/pack_card.py read <LWRMapPack_NNNN.upk>
  python tools/upk/pack_card.py make <lines.txt> <folder> <number 0-9999> "<pack name>"
"""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

import props as legacy_props   # (beside this file: found as this module was)
from pack_lines import (ALIEN_ENUM, INFO_FIELDS, MAP_FIELDS, PICTURE_FIELDS, ZONE_FIELDS, LineError as CardError,  # noqa: F401
                        info_line, info_warnings, map_line, parse_record, picture_line, unknown_keys, zone_line)

FORMAT = 1
TAG = 0x9E2A83C1
VERSION, LICENSEE = 845, 0
ENGINE_VERSION = 8916                       # as LWR's own uncompressed script packages
NAME_FLAGS = 0x0007001000000000
OBJECT_FLAGS = 0x000F000400000000
EXPORT_SIZE = 68
FIRST_NAMES = ('Core', 'Package', 'Class', 'XComMutator', 'LWRMapPackCard', 'Card', 'None')
CARD_FILE = re.compile(r'LWRMapPack_(\d{4})\.upk', re.I)


# ---------------------------------------------------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------------------------------------------------
_NUMBERED = re.compile(r'(.+)_(0|[1-9]\d{0,9})')


def split_name(text):
    """A name as the engine keeps it: (base, number), the number being the trailing _<n> plus one, or 0 without one."""
    m = _NUMBERED.fullmatch(text)
    if m and int(m.group(2)) < 0x7FFFFFFF: return m.group(1), int(m.group(2)) + 1
    return text, 0


def fstring(text):
    if not text: return struct.pack('<i', 0)
    try: data = text.encode('ascii') + b'\0'
    except UnicodeEncodeError:
        data = text.encode('utf-16-le') + b'\0\0'
        return struct.pack('<i', -(len(data) // 2)) + data
    return struct.pack('<i', len(data)) + data


class _Writer:
    def __init__(self):
        self.names = list(FIRST_NAMES)
        self.index = {n: i for i, n in enumerate(self.names)}

    def fname(self, text, split=False):
        base, number = split_name(text) if split else (text, 0)
        if base not in self.index:
            self.index[base] = len(self.names)
            self.names.append(base)
        return struct.pack('<ii', self.index[base], number)

    def tag(self, name, kind, size, at=0):
        return self.fname(name) + self.fname(kind) + struct.pack('<ii', size, at)

    def value(self, name, kind, value, at=0):
        if kind == 'str':
            data = fstring(value)
            return self.tag(name, 'StrProperty', len(data), at) + data
        if kind == 'bool': return self.tag(name, 'BoolProperty', 0, at) + bytes([1 if value else 0])
        if kind == 'float': return self.tag(name, 'FloatProperty', 4, at) + struct.pack('<f', value)
        if kind in ('int', 'ship'): return self.tag(name, 'IntProperty', 4, at) + struct.pack('<i', value)
        if kind == 'name': return self.tag(name, 'NameProperty', 8, at) + self.fname(value, split=True)
        if kind == 'vector':
            return self.tag(name, 'StructProperty', 12, at) + self.fname('Vector') + struct.pack('<fff', *value)
        if kind == 'rotator':
            return self.tag(name, 'StructProperty', 12, at) + self.fname('Rotator') + struct.pack('<iii', *value)
        # an enum: its name after the tag, the value as a name
        return self.tag(name, 'ByteProperty', 8, at) + self.fname(kind) + self.fname(value, split=True)

    def fields(self, line, table):
        return b''.join(self.value(name, kind, line[name]) for name, kind, _ in table)

    def array(self, name, elements):
        body = struct.pack('<i', len(elements)) + b''.join(e + self.fname('None') for e in elements)
        return self.tag(name, 'ArrayProperty', len(body)) + body

    def map(self, line):
        out = self.fields(line, MAP_FIELDS)
        for at, alien in enumerate(line['DynamicAliens']): out += self.value('DynamicAliens', ALIEN_ENUM, alien, at)
        streams = [self.value('MapName', 'str', s['MapName']) + self.value('Loc', 'vector', s['Loc'])
                   + self.value('Rot', 'rotator', s['Rot']) for s in line['StreamingMaps']]
        return out + self.array('StreamingMaps', streams)


def card(pack_name, maps=(), pictures=(), zones=(), fmt=FORMAT, info=()):
    """The card file's bytes. maps, pictures, zones, info: lines as map_line, picture_line, zone_line and info_line
    make them, or the fields those take. The same lines give the same bytes (the package's GUID is made from its
    contents). The MapInfo array is written only when there is such a line (the module's note)."""
    maps = [map_line(m) for m in maps]
    pictures = [picture_line(p) for p in pictures]
    zones = [zone_line(z) for z in zones]
    info = [info_line(i) for i in info]
    w = _Writer()
    props = w.value('PackName', 'str', str(pack_name)) + w.value('Format', 'int', int(fmt))
    props += w.array('Maps', [w.map(m) for m in maps])
    props += w.array('Pictures', [w.fields(p, PICTURE_FIELDS) for p in pictures])
    props += w.array('LZArray', [w.fields(z, ZONE_FIELDS) for z in zones])
    if info: props += w.array('MapInfo', [w.fields(i, INFO_FIELDS) for i in info])
    data = struct.pack('<i', 0) + props + w.fname('None')         # the net index, then the tagged properties
    names = b''.join(fstring(n) + struct.pack('<Q', NAME_FLAGS) for n in w.names)
    imports = (w.fname('Core') + w.fname('Package') + struct.pack('<i', 0) + w.fname('XComMutator')
               + w.fname('Core') + w.fname('Class') + struct.pack('<i', -1) + w.fname('LWRMapPackCard'))
    digest = hashlib.sha256(names + data).digest()

    def summary(name_at, import_at, export_at, depends_at, size):
        s = struct.pack('<IHHi', TAG, VERSION, LICENSEE, size) + fstring('None') + struct.pack('<I', 1)   # package flags
        s += struct.pack('<iiiiiii', len(w.names), name_at, 1, export_at, 2, import_at, depends_at)
        s += struct.pack('<iiii', size, 0, 0, 0)        # import/export GUIDs (none), thumbnails (none)
        s += digest[:16]                                # the package's GUID: never all zeros in practice
        s += struct.pack('<iiii', 1, 1, len(w.names), 1)          # one generation: exports, names, net objects
        s += struct.pack('<iiIi', ENGINE_VERSION, 0, 0, 0)        # engine, cooker, compression flags, chunks
        s += digest[16:20] + struct.pack('<ii', 0, 0)             # package source; packages to cook, texture allocations
        return s

    name_at = len(summary(0, 0, 0, 0, 0))
    import_at = name_at + len(names)
    export_at = import_at + len(imports)
    depends_at = export_at + EXPORT_SIZE
    size = depends_at + 4
    export = (struct.pack('<iii', -2, 0, 0) + w.fname('Card') + struct.pack('<i', 0)      # class, super, outer, name, archetype
              + struct.pack('<Qii', OBJECT_FLAGS, len(data), size)                        # flags, size, offset
              + struct.pack('<Ii', 0, 0) + bytes(16) + struct.pack('<I', 0))              # export flags, net objects, GUID, package flags
    assert len(export) == EXPORT_SIZE
    return summary(name_at, import_at, export_at, depends_at, size) + names + imports + export + struct.pack('<i', 0) + data


def from_lines(pack_name, lines, fmt=FORMAT):
    """(the card's bytes, warnings) from ini text lines: the Maps, Pictures, LZArray and MapInfo lines in their order,
    every other line passed over. A warning names a key no card line carries."""
    maps, pictures, zones, info, warnings = [], [], [], [], []
    for text in lines:
        record = parse_record(text)
        if record is None: continue
        extra = unknown_keys(record)
        if extra:
            warnings.append('%s line %s: a card has no field %s' % (
                record.kind, record.fields.get('Name') or record.fields.get('MapName') or record.fields.get('Map') or '',
                ', '.join(extra)))
        {'Maps': maps, 'Pictures': pictures, 'LZArray': zones, 'MapInfo': info}[record.kind].append(record.fields)
    return card(pack_name, maps, pictures, zones, fmt, info), warnings


# ---------------------------------------------------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------------------------------------------------
class _Reader:
    def __init__(self, data):
        self.data, self.at = data, 0

    def unpack(self, fmt):
        try: values = struct.unpack_from(fmt, self.data, self.at)
        except struct.error: raise CardError('the file ends early') from None
        self.at += struct.calcsize(fmt)
        return values[0] if len(values) == 1 else values

    def string(self):
        count = self.unpack('<i')
        if count == 0: return ''
        size = count if count > 0 else -count * 2
        if self.at + size > len(self.data): raise CardError('a text runs past the file')
        raw = self.data[self.at:self.at + size]
        self.at += size
        return raw[:-1].decode('latin-1') if count > 0 else raw[:-2].decode('utf-16-le')


def _name(names, r):
    index, number = r.unpack('<ii')
    if not 0 <= index < len(names): raise CardError(f'name {index} is outside the name table')
    return names[index] if number == 0 else f'{names[index]}_{number - 1}'


def _properties(names, r, end, arrays):
    """Tagged properties up to None -> {name: value}; an array index above 0 makes the value a list."""
    out = {}
    walk = legacy_props.tags(r.data, r.at, end, names)
    while True:
        try: name, kind, what, at, start, size = next(walk)
        except StopIteration as done:
            r.at = done.value
            return out
        # (an object whose size runs past the file's end leaves the walk reading past it: a struct.error)
        except (ValueError, struct.error) as error: raise CardError(str(error)) from None
        r.at = start
        if kind == 'BoolProperty': value = bool(r.unpack('<B'))
        elif kind == 'StructProperty':
            if size != 12 or what not in ('Vector', 'Rotator'): raise CardError(f'{name}: a {what} struct of {size} bytes')
            value = tuple(r.unpack('<fff' if what == 'Vector' else '<iii'))
        elif kind == 'ByteProperty':
            value = _name(names, r) if size == 8 else r.unpack('<B')
        else:
            stop = r.at + size
            if kind == 'IntProperty': value = r.unpack('<i')
            elif kind == 'FloatProperty': value = r.unpack('<f')
            elif kind == 'StrProperty': value = r.string()
            elif kind == 'NameProperty': value = _name(names, r)
            elif kind == 'ArrayProperty' and name in arrays:
                value = [_properties(names, r, stop, arrays) for _ in range(r.unpack('<i'))]
            else: raise CardError(f'{name}: a {kind} is not something a card holds')
            if r.at != stop: raise CardError(f'{name}: its value ends at {r.at}, its tag says {stop}')
        if at:
            held = out.setdefault(name, [])
            if not isinstance(held, list): held = out[name] = [held]
            while len(held) < at: held.append(None)
            held.append(value)
        else: out[name] = value


def read(data):
    """A card file's bytes -> dict(PackName, Format, Maps, Pictures, LZArray, MapInfo), each line as map_line,
    picture_line, zone_line and info_line give it (a field the file does not hold takes the script's default; a card
    without map info has an empty MapInfo). CardError when it is not a card."""
    if isinstance(data, (str, Path)): data = Path(data).read_bytes()
    r = _Reader(data)
    tag, version, licensee = r.unpack('<IHH')
    if tag != TAG: raise CardError('not a package')
    r.unpack('<i'); r.string(); flags = r.unpack('<I')
    if flags & 0x02000000: raise CardError('a compressed package')
    name_count, name_at, export_count, export_at, import_count, import_at = r.unpack('<iiiiii')
    r.at, names = name_at, []
    for _ in range(name_count):
        names.append(r.string()); r.unpack('<Q')
    r.at, imports = import_at, []
    for _ in range(import_count):
        r.at += 20
        imports.append(_name(names, r))
    r.at = export_at
    for _ in range(export_count):
        cls, _, _ = r.unpack('<iii')
        name = _name(names, r)
        r.unpack('<i'); r.unpack('<Q')
        size, offset = r.unpack('<ii')
        r.unpack('<I'); net = r.unpack('<i')
        r.at += 4 * net + 16 + 4
        if name != 'Card': continue
        if cls >= 0 or -cls - 1 >= len(imports) or imports[-cls - 1] != 'LWRMapPackCard':
            raise CardError('the object Card is not an LWRMapPackCard')
        body = _Reader(data)
        body.at = offset + 4
        props = _properties(names, body, offset + size, ('Maps', 'Pictures', 'LZArray', 'MapInfo', 'StreamingMaps'))
        if body.at != offset + size: raise CardError(f'the properties end at {body.at}, the object at {offset + size}')
        return dict(PackName=props.get('PackName', ''), Format=props.get('Format', 0), version=version, licensee=licensee,
                    Maps=[map_line(m) for m in props.get('Maps') or []],
                    Pictures=[picture_line(p) for p in props.get('Pictures') or []],
                    LZArray=[zone_line(z) for z in props.get('LZArray') or []],
                    MapInfo=[info_line(i) for i in props.get('MapInfo') or []])
    raise CardError('no object named Card')


def number_of(file_name):
    """A card file's number (LWRMapPack_0042.upk -> 42), or None when the name is not a card's."""
    m = CARD_FILE.fullmatch(Path(file_name).name)
    return int(m.group(1)) if m else None


def file_name(number):
    if not 0 <= int(number) <= 9999: raise CardError('a card\'s number is 0 to 9999')
    return 'LWRMapPack_%04d.upk' % int(number)


def main(argv):
    if len(argv) == 3 and argv[1] == 'read':
        print(json.dumps(read(Path(argv[2]).read_bytes()), indent=1))
    elif len(argv) == 6 and argv[1] == 'make':
        data, warnings = from_lines(argv[5], Path(argv[2]).read_text(encoding='latin-1').splitlines())
        target = Path(argv[3]) / file_name(int(argv[4]))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        held = read(data)
        print(target, '-', len(held['Maps']), 'map line(s),', len(held['Pictures']), 'picture line(s),',
              len(held['LZArray']), 'landing line(s),', len(held['MapInfo']), 'map info line(s)')
        for w in warnings + info_warnings(held): print('note:', w)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
