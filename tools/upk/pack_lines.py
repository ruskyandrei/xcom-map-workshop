"""A Long War Rebalance map pack's lines: read, checked, and written as the pack's XComLWRMapPacks.ini.

LWR 3.00.00 beta 18 and later read a map pack from a folder, XEW\\XComGame\\CookedPCConsole\\LWRMapPacks\\<pack>\\,
that holds the maps' files and XComLWRMapPacks.ini (LWR's guide, "LWR Map Packs Guide.txt" in its installer's Install
Help). At each start the game merges that file into its config, LWR copies the lines out and undoes the merge. The
file is

  [XComMutator.LWRMapPacks]                  its first line
  ; ...                                      comments
  +Maps=( ... )                              a map line, as DefaultMaps.ini's [XComGame.XComMapManager] has them
  +Pictures=(Map="...", Picture="...")       a picture of the game's lent to a map
  +LZArray=( ... )                           a landing zone, as DefaultLZMutator.ini's
  +MapInfo=(Map="...", Key="...", Value="...")   what LWR is told of a map (its largest abduction, Hold the Line)

each entry one line with its + (without it the lines overwrite each other), plain text with no byte order mark (with
one the game reads no line of it). A pack's lines are the lines an install's config holds, so a line the install has
is right as it is. The check here reads each line into its fields with the types the game gives them, so that one the
game could not read (a number that is none, a stream with no slot, a slot past any the game's lines use) is named,
with why, before it is written.

  parse_record(text)                    one Maps=( ... ), Pictures=( ... ), LZArray=( ... ) or MapInfo=( ... ) line
                                        -> Record or None
  map_line / picture_line / zone_line / info_line   a Record's fields -> the line's fields, every one, typed
  map_text(fields)                      a map line's fields -> its text (the lab's first-mission pack)
  info_text(map, key, value)            a MapInfo line's text
  workshop_lines(...)                   the pack and build details for one map
  workshop_info(held)                   those details by map file from read_ini
  check_lines(lines)                    the lines typed -> (dict(Maps, Pictures, LZArray, MapInfo), notes); LineError
                                        for a line the game can't read
  ini_text(groups, title, notes)        -> the pack's XComLWRMapPacks.ini, as bytes
  read_ini(data)                        an ini's bytes -> its lines, and the problems that make the game read none or
                                        lose some
  info_warnings(held)                   the map info lines LWR does not know
  enum_warnings(held, enums)            the enum values the game's script does not have
"""
from collections import namedtuple
import re
import struct

FOLDER = 'LWRMapPacks'                     # in CookedPCConsole: a folder in it for each pack
SECTION = '[XComMutator.LWRMapPacks]'
INI_FILE = 'XComLWRMapPacks.ini'
EOL = '\r\n'

# EShipType by position; the game's lines name these, Long War's own UFOs (10 to 14) have no entry and are plain numbers
SHIPS = ('eShip_None', 'eShip_Interceptor', 'eShip_Skyranger', 'eShip_Firestorm', 'eShip_UFOSmallScout',
         'eShip_UFOLargeScout', 'eShip_UFOAbductor', 'eShip_UFOSupply', 'eShip_UFOBattle', 'eShip_UFOEthereal')
SHIP_NUMBER = {name.lower(): i for i, name in enumerate(SHIPS)}

# (field, kind, default) in the order of the game's lines; the enum kinds name the game's enum. The defaults are the
# script's own (bInRotation and NewMap True, InitialChance 20, InitialGain 1.04, the enums' None entries, everything
# else empty or 0)
MAP_FIELDS = (('MapFamily', 'name', 'None'), ('Name', 'str', ''), ('DisplayName', 'str', ''),
              ('MissionType', 'EMissionType', 'eMission_None'), ('bInRotation', 'bool', True),
              ('TimeOfDay', 'EMissionTime', 'eMissionTime_None'), ('ShipType', 'ship', 0),
              ('eRegion', 'EMissionRegion', 'eMissionRegion_None'), ('CouncilType', 'EFCMissionType', 'eFCMType_None'),
              ('NewMap', 'bool', True), ('InitialChance', 'float', 20.0), ('InitialGain', 'float', 1.04))
ALIEN_ENUM, ALIEN_NONE = 'ECharacter', 'eChar_None'
ZONE_FIELDS = (('MapName', 'str', ''), ('MissionType', 'EMissionType', 'eMission_None'),
               ('CouncilType', 'EFCMissionType', 'eFCMType_None'), ('StartLoc', 'vector', (0.0, 0.0, 0.0)),
               ('StartDir', 'name', 'None'), ('ESpawnLoc', 'name', 'None'), ('AltSpawnLoc', 'vector', (0.0, 0.0, 0.0)),
               ('AltSpawnDir', 'name', 'None'))
PICTURE_FIELDS = (('Map', 'str', ''), ('Picture', 'str', ''))
INFO_FIELDS = (('Map', 'str', ''), ('Key', 'str', ''), ('Value', 'str', ''))
# the map info LWR 3.00.00 beta 17 and later read (its DefaultMaps.ini, [XComMutator.LWRMapInfo]): key -> the values
# it knows
INFO_VALUES = {'AlienDensity': ('Light', 'Moderate', 'Heavy', 'Swarming'), 'HoldTheLine': ('No', 'Yes')}
# Diagnostic keys are set by pack export, independent of the project's editable mission settings.
WORKSHOP_FIELDS = {'WorkshopPackName': 'packName', 'WorkshopPackVersion': 'packVersion',
                   'WorkshopMapRevision': 'mapRevision', 'WorkshopBuildVersion': 'buildVersion'}
_WORKSHOP_KEYS = {key.lower(): field for key, field in WORKSHOP_FIELDS.items()}
# the highest StreamingMaps slot a line may give: the game's own lines use a handful, and the game makes an element
# for each slot up to the highest given (review finding 44: StreamingMaps[100000])
MAX_STREAM_SLOT = 99
KINDS = {'maps': 'Maps', 'pictures': 'Pictures', 'lzarray': 'LZArray', 'mapinfo': 'MapInfo'}
ORDER = ('Maps', 'Pictures', 'LZArray', 'MapInfo')          # a map's lines in the ini, as LWR's guide writes them
KEYS = {'Maps': [f for f, _, _ in MAP_FIELDS] + ['DynamicAliens', 'StreamingMaps'],
        'Pictures': [f for f, _, _ in PICTURE_FIELDS], 'LZArray': [f for f, _, _ in ZONE_FIELDS],
        'MapInfo': [f for f, _, _ in INFO_FIELDS]}

Record = namedtuple('Record', 'kind fields')


class LineError(ValueError):
    pass


# ---------------------------------------------------------------------------------------------------------------------
# A line read
# ---------------------------------------------------------------------------------------------------------------------
_KEY = re.compile(r'([A-Za-z_]\w*)\s*(?:\[\s*(\d+)\s*\])?\s*=')
_BARE = re.compile(r'[^,)\s]+')
_HEAD = re.compile(r'\s*[+.]?\s*(Maps|Pictures|LZArray|MapInfo)\s*=\s*\(', re.I)


def _value(text, at):
    while at < len(text) and text[at] in ' \t': at += 1
    if at >= len(text): raise LineError('the line ends where a value should be')
    if text[at] == '"':
        end = text.find('"', at + 1)
        if end < 0: raise LineError('a quoted text is not closed')
        return text[at + 1:end], end + 1
    if text[at] == '(': return _struct(text, at)
    m = _BARE.match(text, at)
    if not m: raise LineError(f'no value at: {text[at:at + 30]}')
    return m.group(0), m.end()


def _struct(text, at):
    """( key=value, key[n]=value, ... ) at text[at] -> (dict, the position after it); key[n] gives {n: value}."""
    at += 1
    out, indexed = {}, set()
    while True:
        while at < len(text) and text[at] in ' \t,': at += 1
        if at >= len(text): raise LineError('a bracket is not closed')
        if text[at] == ')': return out, at + 1
        m = _KEY.match(text, at)
        if not m: raise LineError(f'cannot read at: {text[at:at + 30]}')
        value, at = _value(text, m.end())
        key, slot = m.groups()
        if key in out and (slot is not None) != (key in indexed):
            raise LineError(f'{key} cannot be both a single value and an indexed field')
        if slot is None:
            out[key] = value
        else:
            indexed.add(key)
            out.setdefault(key, {})[int(slot)] = value


def _canonical(fields, known):
    """The fields with the known keys in their own spelling (ini keys are read without regard to capitals)."""
    by_lower = {k.lower(): k for k in known}
    return {by_lower.get(k.lower(), k): v for k, v in fields.items()}


def parse_record(text):
    """A Maps=( ... ), Pictures=( ... ), LZArray=( ... ) or MapInfo=( ... ) ini line (a + or . in front or not) as
    Record(kind, fields): values as their text, nested brackets as dicts, key[n] as {n: value}; the known keys in their
    own spelling. None for any other line (comments, section names, blank lines). A line of one of the four kinds that
    can't be read raises LineError."""
    if isinstance(text, bytes): text = text.decode('latin-1')
    m = _HEAD.match(text)
    if not m: return None
    kind = KINDS[m.group(1).lower()]
    fields, _ = _struct(text, m.end() - 1)
    fields = _canonical(fields, KEYS[kind])
    for key in ('StartLoc', 'AltSpawnLoc'):
        if isinstance(fields.get(key), dict): fields[key] = _canonical(fields[key], 'XYZ')
    if isinstance(fields.get('StreamingMaps'), dict):
        fields['StreamingMaps'] = {
            n: ({k: (_canonical(v, 'XYZ') if k == 'Loc' and isinstance(v, dict)
                     else _canonical(v, ('Pitch', 'Yaw', 'Roll')) if k == 'Rot' and isinstance(v, dict) else v)
                 for k, v in _canonical(s, ('MapName', 'Loc', 'Rot')).items()} if isinstance(s, dict) else s)
            for n, s in fields['StreamingMaps'].items()}
    return Record(kind, fields)


# ---------------------------------------------------------------------------------------------------------------------
# A line typed: each field as the game holds it
# ---------------------------------------------------------------------------------------------------------------------
def _bool(value):
    if isinstance(value, bool): return value
    return str(value).strip().lower() in ('true', '1', 'yes')


def _f32(value):
    """A value as the game's float holds it; a LineError for one that is no number or too large (review finding 44)."""
    try: return struct.unpack('<f', struct.pack('<f', float(value)))[0]
    except (ValueError, TypeError, OverflowError, struct.error): raise LineError(f'not a number the game reads: {value!r}') from None


def _int32(value, what):
    """A value as the game's int holds it, or a LineError."""
    try: number = int(float(value)) if isinstance(value, str) else int(value)
    except (ValueError, TypeError, OverflowError): raise LineError(f'{what} {value!r} is not a whole number') from None
    if not -2 ** 31 <= number < 2 ** 31: raise LineError(f'{what} {value!r} is too large for the game')
    return number


def _vector(value, keys='XYZ'):
    if isinstance(value, dict): return tuple(_f32(value.get(k, 0)) for k in keys)
    if isinstance(value, (tuple, list)) and len(value) == 3: return tuple(_f32(v) for v in value)
    raise LineError(f'not a vector: {value!r}')


def _rotator(value):
    if isinstance(value, dict): return tuple(_int32(value.get(k, 0), k) for k in ('Pitch', 'Yaw', 'Roll'))
    if isinstance(value, (tuple, list)) and len(value) == 3: return tuple(_int32(v, 'a rotator') for v in value)
    raise LineError(f'not a rotator: {value!r}')


def ship_number(value):
    """A ShipType as a number: the entry's number for an eShip_ name, a plain number as it is (LWR's guide: Long War's
    own UFOs, 10 to 14, are written as numbers). A pack line replaces the game's line of its DisplayName and ShipType."""
    if isinstance(value, int) and not isinstance(value, bool): return _int32(value, 'ShipType')
    text = str(value).strip()
    if text.lower() in SHIP_NUMBER: return SHIP_NUMBER[text.lower()]
    try: number = int(text)
    except ValueError: raise LineError(f'ShipType {text!r} is neither an eShip_ name nor a number') from None
    return _int32(number, 'ShipType')


def _typed(kind, value):
    if kind == 'str': return str(value)
    if kind == 'bool': return _bool(value)
    if kind == 'float': return _f32(value)
    if kind == 'ship': return ship_number(value)
    if kind == 'vector': return _vector(value)
    return str(value)       # a name or an enum value


def _line(fields, table):
    return {name: _typed(kind, fields[name]) if name in fields else _typed(kind, default) for name, kind, default in table}


def _stream(value):
    if value is None: value = {}
    if isinstance(value, str): value = {'MapName': value}
    return dict(MapName=str(value.get('MapName', '')), Loc=_vector(value.get('Loc', (0, 0, 0))),
                Rot=_rotator(value.get('Rot', (0, 0, 0))))


def map_line(fields):
    """A map line's fields, every one, typed. `fields`: a Record's, or a line typed before (the same comes back).
    StreamingMaps: {slot: stream} (ini, slots 0 to MAX_STREAM_SLOT) or a list; a slot without a stream is an empty
    element, as the game fills a gap. DynamicAliens: {slot: name}, a list, or one name (slot 0, as an ini line without
    a slot sets it)."""
    line = _line(fields, MAP_FIELDS)
    aliens = fields.get('DynamicAliens') or {}
    if isinstance(aliens, str): aliens = [aliens]
    if isinstance(aliens, dict):
        if any(k not in (0, 1) for k in aliens): raise LineError('DynamicAliens has two slots, 0 and 1')
        aliens = [aliens.get(0, ALIEN_NONE), aliens.get(1, ALIEN_NONE)]
    aliens = [str(a) if a else ALIEN_NONE for a in aliens]
    if len(aliens) > 2: raise LineError('DynamicAliens has two slots')
    line['DynamicAliens'] = (aliens + [ALIEN_NONE, ALIEN_NONE])[:2]
    streams = fields.get('StreamingMaps') or []
    # one stream with no slot (a text, or a bracket of its own) would be read a character or a key at a time
    if isinstance(streams, str) or (isinstance(streams, dict) and not all(isinstance(k, int) for k in streams)):
        raise LineError('StreamingMaps needs its slot: StreamingMaps[0]=(MapName="...")')
    if isinstance(streams, dict):
        if streams and max(streams) > MAX_STREAM_SLOT:
            raise LineError(f'StreamingMaps[{max(streams)}]: a map line takes slots 0 to {MAX_STREAM_SLOT}')
        streams = [streams.get(i) for i in range(max(streams) + 1)] if streams else []
    if len(streams) > MAX_STREAM_SLOT + 1: raise LineError(f'a map line takes {MAX_STREAM_SLOT + 1} streams at most')
    line['StreamingMaps'] = [_stream(s) for s in streams]
    return line


def zone_line(fields):
    return _line(fields, ZONE_FIELDS)


def picture_line(fields):
    return _line(fields, PICTURE_FIELDS)


def info_line(fields):
    return _line(fields, INFO_FIELDS)


def _number(value):
    return '%g' % value if isinstance(value, float) else str(value)


def map_text(fields):
    """A map line's text (without its +) from its fields: every field, in the order and the form of LWR's guide (a
    ShipType past the enum's entries as its number, a stream slot's index kept, an empty slot left out)."""
    line = map_line(fields)
    out = []
    for name, kind, _ in MAP_FIELDS:
        value = line[name]
        if kind in ('str', 'name'): out.append('%s="%s"' % (name, value))
        elif kind == 'bool': out.append('%s=%s' % (name, 'True' if value else 'False'))
        elif kind == 'ship': out.append('%s=%s' % (name, SHIPS[value] if 0 <= value < len(SHIPS) else value))
        else: out.append('%s=%s' % (name, _number(value)))
    out += ['DynamicAliens[%d]=%s' % (i, alien) for i, alien in enumerate(line['DynamicAliens'])]
    for i, s in enumerate(line['StreamingMaps']):
        if not s['MapName']: continue
        out.append('StreamingMaps[%d]=( MapName="%s", Loc=( X=%s, Y=%s, Z=%s ), Rot=( Pitch=%d, Yaw=%d, Roll=%d ) )'
                   % ((i, s['MapName']) + tuple(_number(v) for v in s['Loc']) + tuple(s['Rot'])))
    return 'Maps=( %s )' % ', '.join(out)


def info_text(map_name, key, value):
    """A map info line as an ini block has it, written as LWR's own are."""
    return 'MapInfo=(Map="%s", Key="%s", Value="%s")' % (map_name, key, value)


def workshop_lines(map_name, pack_name, pack_version, revision, build_version):
    """One set of diagnostics for the physical file. Omit missing or invalid legacy build details.
    Quoted INI strings have no escape syntax in this reader."""
    values = dict(packName=pack_name, packVersion=pack_version)
    if type(revision) is int and revision >= 0:
        values['mapRevision'] = revision
    if isinstance(build_version, str) and re.fullmatch(r'[0-9]+(?:\.[0-9]+)+(?:[-+][a-zA-Z0-9.+-]+)?', build_version):
        values['buildVersion'] = build_version
    return [info_text(map_name, key, values[field]) for key, field in WORKSHOP_FIELDS.items() if field in values]


def is_workshop_info(record):
    """A reserved diagnostic entry must never be inherited from a previous export."""
    return record.kind == 'MapInfo' and str(record.fields.get('Key', '')).strip().lower() in _WORKSHOP_KEYS


def workshop_info(held):
    """Read diagnostics for each distinct Maps.Name, including files from older packs with no details.
    Never infer a version from the display name, intro number or another map's metadata."""
    maps = {}
    for record in held['maps']:
        name = record.get('Name')
        if not isinstance(name, str) or not name.strip():
            raise LineError('A map record is missing its file name.')
        maps.setdefault(name.strip().lower(), {'map': name.strip(), **dict.fromkeys(WORKSHOP_FIELDS.values())})
    for entry in held['info']:
        if not all(isinstance(entry.get(k, ''), str) for k in KEYS['MapInfo']):
            raise LineError('MapInfo requires text for Map, Key and Value.')
        row = maps.get(entry.get('Map', '').strip().lower())
        field = _WORKSHOP_KEYS.get(entry.get('Key', '').strip().lower())
        if row is None or not field:
            continue
        value = entry.get('Value', '').strip()
        if not value:
            continue
        if row[field] is not None and row[field] != value:
            raise LineError(f'Conflicting {entry["Key"]} values for {row["map"]}.')
        row[field] = value
    return list(maps.values())


def unknown_keys(record):
    """The keys of a Record that LWR's line of its kind has no field for."""
    return [k for k in record.fields if k not in KEYS[record.kind]]


_TYPED = {'Maps': map_line, 'Pictures': picture_line, 'LZArray': zone_line, 'MapInfo': info_line}


def check_lines(lines):
    """The Maps, Pictures, LZArray and MapInfo lines among `lines` (text, with or without a +) typed, every other line
    passed over: (dict(Maps, Pictures, LZArray, MapInfo), notes). A note names a key LWR's line has no field for (the
    game passes over it); a line the game can't read raises LineError, with why."""
    held, notes = {kind: [] for kind in ORDER}, []
    for text in lines:
        record = parse_record(text)
        if record is None: continue
        extra = unknown_keys(record)
        if extra:
            notes.append('%s line %s: LWR\'s line has no field %s, which the game passes over' % (
                record.kind, record.fields.get('Name') or record.fields.get('MapName') or record.fields.get('Map') or '',
                ', '.join(extra)))
        held[record.kind].append(_TYPED[record.kind](record.fields))
    return held, notes


# ---------------------------------------------------------------------------------------------------------------------
# The pack's ini
# ---------------------------------------------------------------------------------------------------------------------
def _comment(text):
    """A comment's text as one line of ASCII (what is not ASCII written as ?)."""
    text = str(text)
    if '\r' in text or '\n' in text: raise LineError(f'a comment of the pack\'s ini is one line: {text[:60]!r}')
    return text.encode('ascii', 'replace').decode('ascii')


def _data(text):
    """A line of the ini: '+' and the line, which must be one of the four kinds and one line."""
    if not isinstance(text, str): text = text.decode('latin-1')
    if '\r' in text or '\n' in text: raise LineError(f'a line of the pack\'s ini is one line: {text[:60]!r}')
    record = parse_record(text)
    if record is None: raise LineError(f'not a Maps, Pictures, LZArray or MapInfo line: {text[:60]!r}')
    bare = text.lstrip()
    if bare[:1] == '+': return record.kind, bare
    if bare[:1] == '.': raise LineError(f'a line of the pack\'s ini adds itself with +, not .: {text[:60]!r}')
    return record.kind, '+' + text


def ini_text(groups, title, notes=()):
    """The pack's XComLWRMapPacks.ini, as bytes: its section line, a comment naming the pack (`title`) and one for each
    of `notes`, then for each group (heading, lines) a comment naming it (a map) and its lines, each with its +, its
    Maps lines first, then its Pictures, LZArray and MapInfo lines (LWR's guide's order), and a closing comment. Each
    line as given (DefaultMaps.ini's tabs and spaces kept), Latin-1 as the game's configs; comments ASCII; CRLF, no
    byte order mark, a final line end. A line or comment holding a line break, or a line of no kind LWR reads, is a
    LineError."""
    rows = [SECTION, '; ===== %s =====' % _comment(title)] + ['; %s' % _comment(n) for n in notes]
    for heading, lines in groups:
        rows.append('; --- %s ---' % _comment(heading))
        made = [_data(line) for line in lines]
        rows += [text for _, text in sorted(made, key=lambda item: ORDER.index(item[0]))]
    rows.append('; ===== end %s =====' % _comment(title))
    try: return (EOL.join(rows) + EOL).encode('latin-1')
    except UnicodeEncodeError as error:
        raise LineError(f'a line of the pack\'s ini holds a character the game\'s configs can\'t: {error}') from None


def read_ini(data):
    """A pack's XComLWRMapPacks.ini read as the game reads it: dict(lines=[each data line's text without its +, in
    order], maps, pictures, zones, info=[each line's fields, Record.fields], problems=[what makes the game read no line
    of it or lose lines: a byte order mark, a first line other than the section's, a line with no + in front, a line
    that can't be read, lines under another section])."""
    if isinstance(data, str): data = data.encode('latin-1')
    problems = []
    if data[:3] == b'\xef\xbb\xbf':
        problems.append('it starts with a byte order mark (UTF-8): the game reads no line of it')
        text = data[3:].decode('utf-8', 'replace')
    elif data[:2] in (b'\xff\xfe', b'\xfe\xff'):
        problems.append('it starts with a byte order mark (UTF-16): the game reads no line of it')
        text = data[2:].decode('utf-16-le' if data[:2] == b'\xff\xfe' else 'utf-16-be', 'replace')
    else:
        text = data.decode('latin-1')
    rows = text.splitlines()
    first = next((r.strip() for r in rows if r.strip()), '')
    if first.lower() != SECTION.lower():
        problems.append(f'its first line is not {SECTION} ({first[:60]!r}): the game reads no line of it')
    out = dict(lines=[], maps=[], pictures=[], zones=[], info=[], problems=problems)
    where = {'Maps': 'maps', 'Pictures': 'pictures', 'LZArray': 'zones', 'MapInfo': 'info'}
    section, bare, other = None, [], []
    for number, row in enumerate(rows, 1):
        line = row.strip()
        if not line or line.startswith(';'): continue
        if line.startswith('['):
            section = line
            if line.lower() != SECTION.lower(): other.append(number)
            continue
        try: record = parse_record(row)
        except LineError as error:
            problems.append(f'line {number} can\'t be read ({error}): the game skips or misreads it')
            continue
        if record is None: continue
        if section is None or section.lower() != SECTION.lower(): continue
        if not line.startswith('+'):
            bare.append(number)
            continue
        out['lines'].append(row.lstrip()[1:])          # as written after its +, its spacing and blanks at its end kept
        out[where[record.kind]].append(record.fields)
    if bare:
        problems.append('%d line(s) with no + in front (line %s): such lines overwrite each other, and the game keeps '
                        'only the last' % (len(bare), ', '.join(map(str, bare[:5]))))
    if other:
        problems.append('%d section(s) other than %s (line %s): their lines are not the pack\'s'
                        % (len(other), SECTION, ', '.join(map(str, other[:5]))))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# What the game does not know
# ---------------------------------------------------------------------------------------------------------------------
def info_warnings(held):
    """The map info lines (typed or as fields, under held['MapInfo']) that LWR 3.00.00 beta 17 and later do not know:
    another key, or another value of a key it has (INFO_VALUES, spelled as LWR's own lines spell them)."""
    out = []
    for i in held.get('MapInfo') or []:
        i = info_line(i)
        if i['Key'].strip().lower() in _WORKSHOP_KEYS:
            continue
        known = INFO_VALUES.get(i['Key'])
        if known is None: out.append(f'map info of {i["Map"]}: LWR has no key {i["Key"]}')
        elif i['Value'] not in known:
            out.append('map info of %s: %s is %s or %s, not %s' % (i['Map'], i['Key'], ', '.join(known[:-1]), known[-1], i['Value']))
    return out


def enum_warnings(held, enums):
    """The enum values in lines (typed or as fields, under held['Maps'] and held['LZArray']) that the game's script
    lacks. enums: {enum name: its entries' names}; an enum not in it is not checked."""
    lower = {enum: {str(v).lower() for v in values} for enum, values in enums.items()}
    out = []

    def check(where, enum, value):
        if enum in lower and value.lower() not in lower[enum]: out.append(f'{where}: the game has no {enum} {value}')
    for m in held.get('Maps') or []:
        m = map_line(m)
        for name, kind, _ in MAP_FIELDS:
            if kind[0] == 'E': check(m['DisplayName'] or m['Name'], kind, m[name])
        for alien in m['DynamicAliens']: check(m['DisplayName'] or m['Name'], ALIEN_ENUM, alien)
    for z in held.get('LZArray') or []:
        z = zone_line(z)
        for name, kind, _ in ZONE_FIELDS:
            if kind[0] == 'E': check('landing zone of ' + z['MapName'], kind, z[name])
    return out
