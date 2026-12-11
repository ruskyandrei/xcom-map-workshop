"""The game's map configuration files (DefaultMaps.ini, DefaultLZMutator.ini and their kind) as lines of bytes,
read and changed as the editor installs and removes its maps: a record's fields, the streams it names, the record a
first mission plays, a map's landing-zone lines copied under another name, and a change checked against its plan and
written through a temporary file.

The files are Windows text in the game's code page: lines end CRLF (a mixed file or one with a byte-order mark is
refused), and a field's value is read and written as Latin-1. The files' functions take and give lines of bytes, so
a file written back keeps every byte it had outside the planned change. A record's readers and writers (field,
unquoted, set_field, stream_slots, add_stream, slot_streams, renamed_maps, slot_record) take a line of bytes or of text (a line
read as Latin-1, as the Build reads the install's config) and give a line back in the kind they were given; a value
read is text either way. They are the one reader and writer of a record's fields: every other module reads and
writes a `Maps=(...)` record through them.

The installer (installs.py), the map browser (gamemaps.py), the pack export (manager.py) and the Build
(tools/editor/build.py) use these, and the lab's fixture installer (tools/bake/deploy_fixture.py) too.
"""
import os       # (the writes go through atomic_files; tools/bake/tests/test_deploy.py patches mapsini.os.replace)
from pathlib import Path
import re

import atomic_files

EOL = b'\r\n'
FIRST_MISSION = 'eMission_Abduction'      # the kind of mission a new campaign's first mission (the test slot) plays


def lines_of(data):
    if data.startswith(b'\xef\xbb\xbf'):
        raise ValueError('unexpected byte-order mark')
    if data.count(b'\n') != data.count(EOL):
        raise ValueError('mixed line endings')
    return data.split(EOL)


def is_record(line):
    return line.lstrip().startswith(b'Maps=(')


def _text(line):
    """A record line as text: a line of bytes read as Latin-1 (a character a byte, so it goes back byte for byte)."""
    return line.decode('latin1') if isinstance(line, bytes) else line


def _like(text, line):
    """`text` in the kind of `line`: bytes again for a line of bytes."""
    return text.encode('latin1') if isinstance(line, bytes) else text


# A field as the game reads it: its name (not the end of another's: MapName, DisplayName), '=' with any blanks around
# it (a record written by hand may have them, KB-11), and a quoted value or an unquoted one of letters, digits and
# underscores (MissionType=eMission_Abduction, ShipType=10). re.ASCII: a line of text matches as its bytes would,
# whatever Latin-1 letters or blanks it holds.
def _field_re(name, quoted):
    return r'(?<![A-Za-z])' + name + r'\s*=\s*' + (r'"([^"]*)"' if quoted else r'(\w+)')


def field(line, name):
    m = re.search(_field_re(name, True), _text(line), re.ASCII)
    return m.group(1) if m else None


def set_field(line, name, value, quoted=True):
    """The record line with the field set, written as the game's records write one (no blanks around '=')."""
    new = name + ('="' + value + '"' if quoted else '=' + value)
    out, n = re.subn(_field_re(name, quoted), lambda _: new, _text(line), count=1, flags=re.ASCII)
    if n != 1:
        raise ValueError(f'record has no {name}')
    return _like(out, line)


def unquoted(line, name):
    m = re.search(_field_re(name, False), _text(line), re.ASCII)
    return m.group(1) if m else None


def stream_slots(line):
    return [int(k) for k in re.findall(r'StreamingMaps\[\s*(\d+)\s*\]\s*=', _text(line), re.ASCII)]


def add_stream(line, patch):
    """The record line with `patch` streamed in the lowest slot it does not use, written as patchtool writes one."""
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{2,62}', patch):
        raise ValueError(f'bad patch name {patch!r}')
    text = _text(line)
    if re.search(r'MapName="' + patch + r'"', text, re.I | re.ASCII):
        raise ValueError(f'the record streams {patch} already')
    used = set(stream_slots(text))
    k = min(set(range(len(used) + 1)) - used)
    close = text.rindex(')')
    entry = f', StreamingMaps[{k}]=( MapName="{patch}", Loc=( X=0, Y=0, Z=0 ), Rot=( Pitch=0, Yaw=0, Roll=0 ) ) '
    # (the blanks a line of bytes strips: str.rstrip would take Latin-1's no-break space too)
    return _like(text[:close].rstrip(' \t\n\r\x0b\x0c') + entry + text[close:], line), k


PATCH_PREFIX = 'patch_'      # Long War's patch levels (LiQuiD911's patch_*.upk), which a cleared map streams none of


def is_patch(name):
    """Whether a streamed map is one of Long War's patch levels (its name starts patch_, whatever its case)."""
    return name.lower().startswith(PATCH_PREFIX)


def drop_patches(line):
    """(the record line without any stream that is one of Long War's patch levels (is_patch), the names taken out in
    order): a cleared map's record (KNOWN-BUGS.md KB-23, F-163), whose map the patches were made for is gone. As
    drop_streams leaves a record."""
    return drop_streams(line, is_patch)


def drop_for(line, manifest):
    """(the record line without the streams a build's records stream none of, the names taken out in order): every one
    of Long War's patch levels where the manifest says `dropPatches` (a cleared map, or its patch levels' part cleared:
    KB-23, KB-39), else the levels its `dropStreams` names (the patch levels plan, Part D: levels the project switches
    off). `manifest` is a build's manifest, or any record with those two fields; a build from before either (or None)
    drops nothing. The one test of every place that makes a record of a build (installs.py, lab_install.py,
    deploy_fixture.py)."""
    m = manifest or {}
    if m.get('dropPatches'):
        return drop_patches(line)
    names = [n for n in m.get('dropStreams') or [] if isinstance(n, str)]
    return drop_streams(line, names) if names else (line, [])


def drops_of(manifest):
    """The fields of a build's manifest drop_for reads ({dropPatches?, dropStreams?}), for a caller that hands them on."""
    m = manifest or {}
    return {k: m[k] for k in ('dropPatches', 'dropStreams') if m.get(k)}


def drop_streams(line, names):
    """(the record line without the streams `names` names, the names taken out in order). `names`: stream names,
    matched whatever their case as the game matches a map's name, or a test of a stream's name (drop_patches gives
    is_patch). The streams left keep their order and their slots, renumbered from 0 only where a taken slot would
    leave a gap before one of them (a travel loads only the slots before the first gap: T-08). An added kind's record
    leaves out a level of its template that only speaks this way (kismet_talk.talk_only_level; the fixes batch plan,
    C1)."""
    if callable(names):
        wanted = names
    else:
        lowered = {n.lower() for n in names}
        wanted = lambda n: n.lower() in lowered  # noqa: E731
    text = _text(line)
    # an entry: StreamingMaps[k]=( MapName="...", Loc=( ... ), Rot=( ... ) ), with the comma before it
    entry = re.compile(r',?[ \t]*StreamingMaps\[\s*(\d+)\s*\]\s*=\s*\(\s*MapName\s*=\s*"([^"]*)"(?:[^()]|\([^()]*\))*\)',
                       re.ASCII)
    dropped, kept = [], []
    for m in entry.finditer(text):
        (dropped if wanted(m.group(2)) else kept).append(m)
    if not dropped:
        return line, []
    out = text
    for m in sorted(dropped, key=lambda m: m.start(), reverse=True):
        out = out[:m.start()] + out[m.end():]
    slots = [int(m.group(1)) for m in kept]
    if sorted(slots) != list(range(len(slots))):
        order = {k: n for n, k in enumerate(sorted(slots))}
        out = re.sub(r'StreamingMaps\[\s*(\d+)\s*\]', lambda m: 'StreamingMaps[%d]' % order[int(m.group(1))], out, flags=re.ASCII)
    if any(wanted(n) for n in slot_streams(out)) or len(slot_streams(out)) != len(kept):
        raise ValueError('a record\'s streams could not be read to take %s out' % ', '.join(m.group(2) for m in dropped))
    return _like(out, line), [m.group(2) for m in dropped]


def slot_record(lines, bases):
    """Which of a map's records (indices) the test slot plays: the first mission is an abduction, so the map's own
    abduction record if it has one, else its first record that is no council mission (whose type and streams a
    bomb or rescue needs), else its first."""
    council = lambda i: (unquoted(lines[i], 'CouncilType') or 'eFCMType_None') != 'eFCMType_None'  # noqa: E731
    return next((i for i in bases if unquoted(lines[i], 'MissionType') == FIRST_MISSION and not council(i)),
                next((i for i in bases if not council(i)), bases[0]))


def slot_streams(line):
    return re.findall(r'MapName="([^"]+)"', _text(line))


def renamed_maps(line, names):
    """The line with each MapName that `names` ({old: new}, the old name matched whatever its case) has naming the new
    one, written as the game's records write it: a record's streams, a landing-zone line's map."""
    lookup = {old.lower(): new for old, new in names.items()}
    out = re.sub(_field_re('MapName', True),
                 lambda m: 'MapName="%s"' % lookup[m.group(1).lower()] if m.group(1).lower() in lookup else m.group(0),
                 _text(line), flags=re.ASCII)
    return _like(out, line)


def plan_lz(lines, base, variant, note):
    tag = f'MapName="{variant}"'.encode()
    if any(tag in l for l in lines):
        return None, []
    mine = [i for i, l in enumerate(lines) if f'MapName="{base}"'.encode() in l and not l.lstrip().startswith(b';')]
    if not mine:
        # a map that lands no Skyranger (TempleShip) has none, and its variant needs none (patchtool warns likewise)
        return None, []
    new = [f';{variant} locations = copy of {base} ({note})'.encode()]
    new += [lines[i].replace(f'MapName="{base}"'.encode(), tag) for i in mine]
    return mine[-1] + 1, new


def check_change(old, new, replaced=(), inserted=None, removed=None):
    """new must be old with only these changes: lines replaced at the given indices, or a run of lines inserted
    (at, count) or removed (at, count)."""
    if inserted:
        at, n = inserted
        ok = new[:at] == old[:at] and new[at + n:] == old[at:]
    elif removed:
        at, n = removed
        ok = old[:at] == new[:at] and old[at + n:] == new[at:]
    else:
        ok = len(old) == len(new) and {i for i, (a, b) in enumerate(zip(old, new)) if a != b} <= set(replaced)
    if not ok:
        raise ValueError('planned change touches other lines')


def write_checked(path, new_lines):
    """The lines written to `path` through a temporary file beside it, read back, then put in its place with a replace:
    a crash or a forced stop mid-write never leaves the game's config file cut short, and one that does not read back
    as written never replaces it (review finding 2)."""
    path = Path(path)
    temp = path.with_name(f'.{path.name}.write.tmp')
    try:
        temp.write_bytes(EOL.join(new_lines))
        if lines_of(temp.read_bytes()) != new_lines:
            raise ValueError(f'{path} did not read back as written')
        # (tried again while another process holding the file a moment, a virus scanner or an editor, makes Windows
        # refuse the replace)
        atomic_files.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
