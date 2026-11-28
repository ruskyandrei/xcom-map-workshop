"""The map pack game test's hands: a pack put into a lab copy as a player would, taken out again with a check that
nothing else changed, a pack that makes a new campaign's first mission play a pack map, and the game's log read.

  python tools/lab/pack_test.py put <pack zip or folder> --game <lab copy> [--old-place] [--over] [--hash]
  python tools/lab/pack_test.py first-mission <map> --game <lab copy>        (--off takes it away)
  python tools/lab/pack_test.py take --game <lab copy>
  python tools/lab/pack_test.py read <Launch.log> [--pack <pack.json or XComLWRMapPacks.ini>] [--json]

Long War Rebalance 3.00.00 beta 18 and later read a map pack from a folder in XEW\\XComGame\\CookedPCConsole\\LWRMapPacks
that holds its maps and its XComLWRMapPacks.ini (tools/upk/pack_lines.py); copied in, it is installed, deleted, it is
out. Only lab copies (the marker XComLab-copy.txt) are written to.

- put: copies the pack's folder (the one holding XComLWRMapPacks.ini; from a zip or a folder above it, the one in it
  that does) into CookedPCConsole\\LWRMapPacks, made if it is not there, and does nothing else. --old-place copies it
  where the editor 0.6.0 to 0.7.2 put a pack, CookedPCConsole\\<Folder>, with this pack's old card (as a player who
  copied an old version by hand has it), to see Install.cmd take it out: the old zip's folder with its real card, or
  a new pack's folder without its ini and with a stand-in named as pack.json's oldCard (Install.cmd goes by the
  name; it deletes the stand-in before the game starts). Before the first put it notes what the copy's Config and
  CookedPCConsole hold (Config by SHA-256; CookedPCConsole by size and time, --hash for SHA-256 there too, which takes
  minutes) in <lab copy>\\XComLab-pack-test.json. A folder of the same name is replaced, as copying a newer version
  over does not: --over copies over what is there instead.
- first-mission: a new campaign's first mission asks for its map by one display name (installs.FIRST_MISSIONS). The
  test pack, LWRMapPacks\\zzXComLabFirstMission, holds one line: that display name and the install's own record for
  it, with the file, family and streamed maps of a pack line for <map> (looked up in the packs under LWRMapPacks).
  Its folder's name sorts last, and the later folder wins a display name, so the first mission plays <map>. A lab
  tool only: left in, every new campaign on that copy starts there.
- take: deletes the folders put and the test pack (and LWRMapPacks when the test made it and nothing else is in it),
  then compares the copy with the note: nothing else may differ.
- read: the log's map pack lines as a table (the lines of LWR 3.00.00 beta 18 and 19): the pack folders the engine
  found and dropped, each folder's counts, lines skipped and why, lines in several packs, what `Mutate LWRMapTest
  Packs` listed, each mission start with its map line and streamed levels, map info, pictures, landing lines. With
  --pack (a pack.json, or a pack's XComLWRMapPacks.ini) a verdict per map line (found and used, or why not) and the
  folder's counts against the pack's. Exit code 1 when a line of the pack was skipped or not used, or a count differs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'viewer'), str(HERE.parent / 'upk')]
import installs  # noqa: E402
import pack_lines  # noqa: E402

MARKER = 'XComLab-copy.txt'
NOTE = 'XComLab-pack-test.json'
FIRST_FOLDER = 'zzXComLabFirstMission'
OLD_FIRST_FOLDER = 'XComLabFirstMission'       # (the card of before, in a folder of its own under CookedPCConsole)
CARD = re.compile(r'LWRMapPack_\d{4}\.upk', re.I)
STAND_IN = (b'A stand-in for this map pack\'s old card, put by the XCOM Map Workshop\'s lab test (tools/lab/pack_test.py) '
            b'to see the pack\'s Install.cmd take an old copy out. It is no package.\r\n')


class TestError(Exception):
    pass


def cooked(game): return Path(game) / 'XEW' / 'XComGame' / 'CookedPCConsole'
def config(game): return Path(game) / 'XEW' / 'XComGame' / 'Config'
def packs_root(game): return cooked(game) / pack_lines.FOLDER


def check_copy(game):
    game = Path(game)
    if not cooked(game).is_dir(): raise TestError(f'{game} is not a game folder (no XEW\\XComGame\\CookedPCConsole)')
    if not (game / MARKER).is_file(): raise TestError(f'{game} is not a lab copy (no {MARKER}): nothing is written there')
    return game


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''): digest.update(block)
    return digest.hexdigest()


def survey(game, hashed=False):
    """What the copy holds: {'config': {name: sha256}, 'cooked': {relative path: [size, time] or sha256}}."""
    held = {'config': {}, 'cooked': {}}
    for path in sorted(config(game).rglob('*')):
        if path.is_file(): held['config'][path.relative_to(config(game)).as_posix()] = _sha256(path)
    root = cooked(game)
    for path in sorted(root.rglob('*')):
        if not path.is_file(): continue
        stat = path.stat()
        held['cooked'][path.relative_to(root).as_posix()] = _sha256(path) if hashed else [stat.st_size, stat.st_mtime_ns]
    return held


def differences(before, after):
    """What differs between two surveys, as lines."""
    out = []
    for part in ('config', 'cooked'):
        a, b = before[part], after[part]
        out += [f'{part}: {name} is gone' for name in a if name not in b]
        out += [f'{part}: {name} is new' for name in b if name not in a]
        out += [f'{part}: {name} changed' for name in a if name in b and a[name] != b[name]]
    return out


def read_note(game):
    try: return json.loads((Path(game) / NOTE).read_text(encoding='utf-8'))
    except (OSError, ValueError): return None


def write_note(game, note):
    (Path(game) / NOTE).write_text(json.dumps(note, indent=1) + '\n', encoding='utf-8', newline='\n')


def _note(game, hashed=False, echo=print):
    """The copy's note, made (what it holds now) when there is none yet."""
    note = read_note(game)
    if note is None:
        echo('noting what the copy holds ...')
        note = dict(schema='xcom-lab/pack-test', hashed=hashed, before=survey(game, hashed=hashed), folders=[],
                    madeRoot=not packs_root(game).exists())
        write_note(game, note)
    return note


def _has_ini(folder): return any(p.is_file() and p.name.lower() == pack_lines.INI_FILE.lower() for p in folder.iterdir())
def _has_card(folder): return any(p.is_file() and CARD.fullmatch(p.name) for p in folder.iterdir())


def pack_folder(source, old=False):
    """The folder of a pack: the one holding XComLWRMapPacks.ini (with `old`, a card will do too, as an old zip's
    folder has): `source` itself, or the one folder under it, its CookedPCConsole or its CookedPCConsole\\LWRMapPacks
    (an exported pack, unzipped) that does."""
    source = Path(source)
    if not source.is_dir(): raise TestError(f'{source} is not a folder')
    good = (lambda f: _has_ini(f) or _has_card(f)) if old else _has_ini
    if good(source): return source
    places = [source, source / 'CookedPCConsole', source / 'CookedPCConsole' / pack_lines.FOLDER, source / pack_lines.FOLDER]
    found = [p for place in places if place.is_dir() for p in sorted(place.iterdir()) if p.is_dir() and good(p)]
    if len(found) != 1:
        raise TestError(f'{source}: {len(found)} folders with a {pack_lines.INI_FILE}{" or a card" if old else ""} in it; one is wanted')
    return found[0]


def _pack_json(source, folder):
    """The pack.json of an unzipped pack (at its root: `source`, or above CookedPCConsole\\LWRMapPacks\\<Folder>), or
    None."""
    for place in (Path(source), folder.parent.parent.parent):
        if (place / 'pack.json').is_file():
            try: return json.loads((place / 'pack.json').read_text(encoding='utf-8'))
            except ValueError: return None
    return None


def put(source, game, over=False, hashed=False, old_place=False, echo=print):
    """The pack's folder copied into the copy's LWRMapPacks (or, `old_place`, into CookedPCConsole itself with its old
    card, as 0.6.0 to 0.7.2 had it). Returns the folder there."""
    game = check_copy(game)
    source = Path(source)
    with tempfile.TemporaryDirectory() as temp:
        if source.is_file():
            with zipfile.ZipFile(source) as z: z.extractall(temp)
            source = Path(temp)
        folder = pack_folder(source, old=old_place)
        described = _pack_json(source, folder)
        note = _note(game, hashed, echo)
        relative = folder.name if old_place else f'{pack_lines.FOLDER}/{folder.name}'
        target = cooked(game) / relative
        if target.exists() and relative not in note['folders']:
            raise TestError(f'{target} is there already and this test did not put it')
        if target.exists() and not over: shutil.rmtree(target)
        target.mkdir(parents=True, exist_ok=True)
        for path in sorted(folder.iterdir()):
            if not path.is_file() or (old_place and path.name.lower() == pack_lines.INI_FILE.lower()): continue
            shutil.copyfile(path, target / path.name)
        if old_place and not _has_card(target):
            card = (described or {}).get('oldCard')
            if not card or not CARD.fullmatch(card): raise TestError(f'{source} has no pack.json naming its old card (oldCard)')
            (target / card).write_bytes(STAND_IN)
        if relative not in note['folders']: note['folders'].append(relative)
        write_note(game, note)
        files = sorted(p.name for p in target.iterdir())
        echo(f'put {target}: {len(files)} file(s)')
        for name in files: echo(f'  {name}')
        return target


def installed_packs(game):
    """[(the pack's folder, its ini read: pack_lines.read_ini)] of every pack under the copy's LWRMapPacks, by name."""
    out = []
    root = packs_root(game)
    if not root.is_dir(): return out
    for folder in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        ini = next((p for p in folder.iterdir() if p.is_file() and p.name.lower() == pack_lines.INI_FILE.lower()), None) \
            if folder.is_dir() else None
        if ini is not None: out.append((folder, pack_lines.read_ini(ini.read_bytes())))
    return out


def intro_record(game):
    """The install's own record for the first mission's display name, as a pack line's fields (typed)."""
    for raw in (config(game) / 'DefaultMaps.ini').read_bytes().splitlines():
        try: record = pack_lines.parse_record(raw)
        except pack_lines.LineError: continue
        if record is not None and record.kind == 'Maps' and record.fields.get('DisplayName') in installs.FIRST_MISSION:
            return pack_lines.map_line(record.fields)
    raise TestError('the copy\'s DefaultMaps.ini has no record with the first mission\'s display name')


def first_mission_line(game, map_name, packs=None):
    """The test pack's one line (typed): the first mission's record with the file, family and streams of a pack line
    for `map_name` (an abduction's line when the map has one)."""
    packs = installed_packs(game) if packs is None else packs
    lines = [pack_lines.map_line(m) for folder, held in packs if folder.name != FIRST_FOLDER for m in held['maps']
             if str(m.get('Name', '')).lower() == map_name.lower()]
    if not lines: raise TestError(f'no pack under {pack_lines.FOLDER} has a line for the map {map_name}')
    lines.sort(key=lambda m: m['MissionType'] != 'eMission_Abduction')
    line = dict(intro_record(game))
    line.update(Name=lines[0]['Name'], MapFamily=lines[0]['MapFamily'], StreamingMaps=lines[0]['StreamingMaps'])
    return line


def first_mission(game, map_name=None, off=False, echo=print):
    game = check_copy(game)
    folder = packs_root(game) / FIRST_FOLDER
    if off:
        for gone in (folder, cooked(game) / OLD_FIRST_FOLDER):
            if gone.exists(): shutil.rmtree(gone)
        note = read_note(game)
        if note and note.get('madeRoot') and packs_root(game).is_dir() and not any(packs_root(game).iterdir()):
            packs_root(game).rmdir()
        echo(f'the first mission pack is out of {game}')
        return None
    line = first_mission_line(game, map_name)
    _note(game, echo=echo)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / pack_lines.INI_FILE
    target.write_bytes(pack_lines.ini_text([(f'the first mission on {line["Name"]}', [pack_lines.map_text(line)])],
                                           'First mission test (the XCOM Map Workshop lab)'))
    echo(f'{target}: a new campaign\'s first mission plays {line["Name"]}')
    echo(f'  as {line["DisplayName"]!r}, streams {[s["MapName"] for s in line["StreamingMaps"] if s["MapName"]]}')
    return target


def take(game, echo=print):
    """The folders put and the test pack deleted; True when the copy is then as the note says it was."""
    game = check_copy(game)
    note = read_note(game)
    if note is None: raise TestError(f'{game} has no note of a pack test ({NOTE})')
    for name in note['folders'] + [f'{pack_lines.FOLDER}/{FIRST_FOLDER}', OLD_FIRST_FOLDER]:
        target = cooked(game) / name
        if target.exists():
            shutil.rmtree(target)
            echo(f'deleted {target}')
    for name in note.get('caches') or []:      # (a note from when exported packs put caches beside the folder)
        if (cooked(game) / name).is_file():
            (cooked(game) / name).unlink()
            echo(f'deleted {cooked(game) / name}')
    if note.get('madeRoot') and packs_root(game).is_dir() and not any(packs_root(game).iterdir()):
        packs_root(game).rmdir()
        echo(f'deleted {packs_root(game)}')
    different = differences(note['before'], survey(game, hashed=note.get('hashed', False)))
    if different:
        echo(f'the copy differs from before the test in {len(different)} place(s):')
        for line in different[:60]: echo(f'  {line}')
        echo(f'the note stays ({game / NOTE})')
        return False
    (game / NOTE).unlink()
    echo('the copy is as it was before the test')
    return True


# ---------------------------------------------------------------------------------------------------------------------
# The log (the lines of LWR 3.00.00 beta 18 and 19's script and the engine's DLC finder)
# ---------------------------------------------------------------------------------------------------------------------
_READ = re.compile(r'(?P<when>.*): (?P<folders>\d+) pack folder\(s\), (?P<inis>\d+) ini\(s\) read and their merge undone; '
                   r'DefaultLWRMapPacks\.ini has (?P<ini>\d+) map line\(s\) again')
_FOLDER = re.compile(r'folder \'(?P<name>[^\']*)\': (?P<maps>\d+) map line\(s\), (?P<pictures>\d+) picture line\(s\), '
                     r'(?P<zones>\d+) LZ line\(s\), (?P<info>\d+) map info line\(s\)')
_NO_INI = re.compile(r'folder \'(?P<name>[^\']*)\': no XComLWRMapPacks\.ini')
_NO_FOLDERS = re.compile(r'no pack folders in (?P<root>.*?) \(')
_PACKS = re.compile(r'^Packs: (?P<count>\d+) pack\(s\)')
_SUMMARY = re.compile(r'Map packs: (?P<packs>\d+) pack\(s\), (?P<maps>\d+) map line\(s\) \((?P<ini>\d+) from '
                      r'DefaultLWRMapPacks\.ini\), (?P<used>\d+) used, (?P<info>\d+) map info line\(s\)')
_KEPT = re.compile(r'(?P<count>\d+) replaced or out-voted line\(s\) kept out of rotation')
_AMONG = re.compile(r"^it is among the game's \d+ maps of its type")
_SKIPPED = re.compile(r'skipped \'(?P<display>.*)\' \((?P<source>.*)\): map file \'(?P<file>[^\']*)\' is not installed')
_SEVERAL = re.compile(r'\'(?P<display>.*)\' is in several packs: (?P<source>.*) \(file \'(?P<file>[^\']*)\'\) is used, over (?P<lost>.*)')
_LOOKED = re.compile(r'looked for (?P<looked>\d+) map file\(s\), (?P<missing>\d+) missing')
_MERGED = re.compile(r'(?P<when>.*): merged - (?P<what>.*)')
_FINDS = re.compile(r'\s*\'(?P<display>.*)\': the game finds it \(file \'(?P<file>[^\']*)\', type (?P<type>\d+), in rotation (?P<rotation>\w+)\)')
_NOT_FOUND = re.compile(r'\s*\'(?P<display>.*)\': the game does NOT find it')
_LISTED = re.compile(r'\s*\'(?P<display>.*)\', file \'(?P<file>[^\']*)\', from (?P<source>.*?): (?P<state>used|NOT used.*)')
_START = re.compile(r'mission start \(from a save (?P<save>\w+)\): map file \'(?P<mapFile>[^\']*)\'; the game\'s map line '
                    r'\'(?P<display>.*)\' \(file \'(?P<file>[^\']*)\', type (?P<type>\d+)\); streamed levels:(?P<levels>.*)')
_NO_PICTURE = re.compile(r'no picture for pack map (?P<map>\S+)')
_ZONES = re.compile(r'XComLZMutator: (?P<count>\d+) LZ line\(s\) from map packs added')
_ZONE_VALUE = re.compile(r'XComLZMutator: map pack LZ value \'(?P<value>.*)\' not known')
_INFO = re.compile(r'LWRMAPINFO: (?P<key>\w+) = (?P<value>\S+) \((?P<source>.*)\)\s*$')
_DLC_FOUND = re.compile(r'DevDlc: Found DLC dir (?P<name>.+?)\s*$')
_DLC_MERGED = re.compile(r'Merged DLC config file \((?P<file>[^)]*)\)')
_REMOVING = re.compile(r'Removing\s*:\s*(?P<name>.+?)\s*$')
_NUMBERS = ('folders', 'inis', 'ini', 'maps', 'pictures', 'zones', 'info', 'count', 'packs', 'used', 'looked', 'missing', 'type')


def read_log(text):
    """The log's map pack lines, sorted by kind (see the module notes)."""
    out = dict(reads=[], folders=[], noIni=[], noFolders=[], packs=[], summary=[], kept=[], skipped=[], several=[], looked=[],
               merged=[], finds=[], notFound=[], listed=[], starts=[], peeks=[], noPicture=[], frames=[], zonesAdded=[],
               zoneValues=[], info=[], dlcFound=[], dlcMerged=[], removing=[], among=0, other=[])
    for raw in text.splitlines():
        frame = raw.find('MAPFRAME')
        if frame >= 0 and 'LWRMAPPACK' not in raw:
            out['frames'].append(raw[frame:].strip())
            continue
        for pattern, key in ((_ZONES, 'zonesAdded'), (_ZONE_VALUE, 'zoneValues')):
            m = pattern.search(raw)
            if m: out[key].append(int(m['count']) if key == 'zonesAdded' else m['value'])
        for pattern, key in ((_DLC_FOUND, 'dlcFound'), (_DLC_MERGED, 'dlcMerged'), (_REMOVING, 'removing')):
            m = pattern.search(raw)
            if m and 'LWRMAPPACK' not in raw: out[key].append(m.group(1))
        m = _INFO.search(raw)
        if m: out['info'].append(m.groupdict())
        at = raw.find('LWRMAPPACK:')
        if at < 0: continue
        body = raw[at + len('LWRMAPPACK:'):].strip()
        if _AMONG.match(body):          # (after each line the game finds: counted, not listed)
            out['among'] += 1
            continue
        for pattern, key in ((_READ, 'reads'), (_NO_INI, 'noIni'), (_FOLDER, 'folders'), (_NO_FOLDERS, 'noFolders'),
                             (_SUMMARY, 'summary'), (_PACKS, 'packs'), (_KEPT, 'kept'), (_SKIPPED, 'skipped'),
                             (_SEVERAL, 'several'), (_LOOKED, 'looked'), (_START, 'starts'), (_FINDS, 'finds'),
                             (_NOT_FOUND, 'notFound'), (_LISTED, 'listed'), (_NO_PICTURE, 'noPicture'), (_MERGED, 'merged')):
            m = pattern.search(body) if key not in ('finds', 'notFound', 'listed') else pattern.match(body)
            if not m: continue
            found = m.groupdict()
            for number in _NUMBERS:
                if number in found: found[number] = int(found[number])
            if key == 'starts':
                found['save'] = found['save'].lower() == 'true'
                found['levels'] = [level for level in re.split(r'[,;\s]+', found['levels']) if level]
            if key in ('noPicture', 'noIni', 'noFolders', 'packs', 'kept'):
                found = found.get('map') or found.get('name') or found.get('root') or found.get('count')
            if found not in out[key] or key in ('reads', 'starts'): out[key].append(found)
            break
        else:
            if body.startswith('Peek '): out['peeks'].append(body)
            else: out['other'].append(body)
    return out


def _described(source):
    source = Path(source)
    if source.suffix.lower() == '.ini':
        return None, pack_lines.read_ini(source.read_bytes()), source.parent.name
    described = json.loads(source.read_text(encoding='utf-8'))
    lines = (described.get('ini') or {}).get('lines')
    if lines is None: lines = (described.get('card') or {}).get('lines')       # a pack of schema 2 (its card's lines)
    if lines is None: raise TestError(f'{source} has no pack lines (a pack from before cards)')
    return described, dict(lines=lines), described.get('folder')


def map_lines_of(source):
    """[(DisplayName, Name)] of a pack's map lines, from its pack.json (schema 3: ini.lines; schema 2: card.lines) or
    its XComLWRMapPacks.ini."""
    _, held, _ = _described(source)
    records = [pack_lines.parse_record(line) for line in held['lines']]
    return [(r.fields.get('DisplayName', ''), r.fields.get('Name', '')) for r in records if r is not None and r.kind == 'Maps']


def expected(source):
    """What the game's log should say of the pack's folder: dict(folder, maps, pictures, zones, info), the counts of
    its lines (from its pack.json or its ini)."""
    _, held, folder = _described(source)
    kinds = [r.kind for r in (pack_lines.parse_record(line) for line in held['lines']) if r is not None]
    return dict(folder=folder, maps=kinds.count('Maps'), pictures=kinds.count('Pictures'), zones=kinds.count('LZArray'),
                info=kinds.count('MapInfo'))


def verdicts(log, lines, folder=None):
    """One verdict per pack line: (DisplayName, file, ok, what the log says). `folder`: the pack's folder, whose
    dropping by the engine or missing ini fails every line."""
    skipped = {(s['display'].lower(), s['file'].lower()) for s in log['skipped']}
    lost = {}
    for s in log['several']: lost.setdefault(s['display'].lower(), s)
    listed = {(l['display'].lower(), l['file'].lower()): l['state'] for l in log['listed']}
    started = {}
    for s in log['starts']: started.setdefault(s['mapFile'].lower(), []).append(s)
    dropped = folder is not None and folder.lower() in {r.lower() for r in log['removing']}
    no_ini = folder is not None and folder.lower() in {n.lower() for n in log['noIni']}
    out = []
    for display, name in lines:
        key = (display.lower(), name.lower())
        said, ok = [], True
        if dropped: said, ok = [f'the engine dropped the folder ("Removing : {folder}"): the exe is not LWR\'s patched one'], False
        elif no_ini: said, ok = [f'the folder {folder} has no XComLWRMapPacks.ini the game read'], False
        elif not log['reads'] and not log['folders']: said, ok = ['the log has no pack folders read'], False
        elif key in skipped: said, ok = ['skipped: its map file is not installed'], False
        elif key in listed:
            said.append(listed[key])
            ok = listed[key] == 'used'
        elif display.lower() in lost and lost[display.lower()]['file'].lower() != name.lower():
            said, ok = [f'another pack\'s line is used: {lost[display.lower()]["source"]}'], False
        else: said.append('not skipped')
        for s in started.get(name.lower(), []):
            same = s['display'].lower() == display.lower() and s['file'].lower() == name.lower()
            if same: said.append('a mission started on it under this line' + (' (from a save)' if s['save'] else ''))
        out.append((display, name, ok, '; '.join(said)))
    return out


def report(log, lines=None, want=None, echo=print):
    """The log's lines as a table; True when no map line of the pack (`lines`) was skipped or left unused and the
    pack's folder (`want`, expected()) has the counts it should."""
    for name in log['dlcFound']: echo(f'engine found pack folder: {name}')
    for name in log['removing']: echo(f'engine DROPPED: {name} (the exe is not LWR\'s patched one)')
    for file in log['dlcMerged']: echo(f'merged into the config: {file}')
    for f in log['folders']:
        echo(f'folder {f["name"]!r}: {f["maps"]} map, {f["pictures"]} picture, {f["zones"]} landing, {f["info"]} map info line(s)')
    for name in log['noIni']: echo(f'folder {name!r}: no XComLWRMapPacks.ini')
    for root in log['noFolders']: echo(f'no pack folders in {root}')
    for r in log['reads']:
        echo(f'pack folders read ({r["when"]}): {r["folders"]} folder(s), {r["inis"]} ini(s); DefaultLWRMapPacks.ini has {r["ini"]} map line(s)')
    if not log['reads'] and not log['folders']: echo('no pack folders read in this log')
    for s in log['summary']: echo(f'summary: {s["packs"]} pack(s), {s["maps"]} map line(s), {s["used"]} used, {s["info"]} map info')
    for n in log['packs']: echo(f'Mutate LWRMapTest Packs: {n} pack(s)')
    for l in log['looked']: echo(f'map files looked for: {l["looked"]}, missing: {l["missing"]}')
    for m in log['merged']: echo(f'merged ({m["when"]}): {m["what"]}')
    for n in log['kept']: echo(f'kept out of rotation for old saves: {n}')
    for s in log['skipped']: echo(f'skipped: {s["display"]!r} ({s["source"]}): file {s["file"]} not installed')
    for s in log['several']: echo(f'in several packs: {s["display"]!r}: {s["source"]} (file {s["file"]}) used, over {s["lost"]}')
    for l in log['listed']: echo(f'listed: {l["display"]!r}, file {l["file"]}, from {l["source"]}: {l["state"]}')
    for f in log['finds']: echo(f'found by the game: {f["display"]!r} (file {f["file"]}, type {f["type"]}, in rotation {f["rotation"]})')
    for f in log['notFound']: echo(f'NOT found by the game: {f["display"]!r}')
    for s in log['starts']:
        echo(f'mission start{" (from a save)" if s["save"] else ""}: map file {s["mapFile"]}; map line {s["display"]!r} '
             f'(file {s["file"]}, type {s["type"]}); streamed: {", ".join(s["levels"]) or "none"}')
    for i in log['info']: echo(f'map info: {i["key"]} = {i["value"]} ({i["source"]})')
    for n in log['zonesAdded']: echo(f'landing lines from packs added: {n}')
    for v in log['zoneValues']: echo(f'landing value not known: {v}')
    for p in log['peeks']: echo(f'peek: {p}')
    for m in log['noPicture']: echo(f'no picture for pack map {m}')
    for f in log['frames']: echo(f'frame: {f}')
    for o in log['other']: echo(f'other: {o}')
    good = True
    if want is not None:
        echo('')
        mine = [f for f in log['folders'] if f['name'].lower() == str(want['folder']).lower()]
        counts = {k: want[k] for k in ('maps', 'pictures', 'zones', 'info')}
        if not mine:
            good = False
            echo(f'NOT folder {want["folder"]!r}: the log has no line of its counts (the pack has {counts})')
        for f in mine[:1]:
            theirs = {k: f[k] for k in counts}
            good = good and theirs == counts
            echo(f'{"ok " if theirs == counts else "NOT"} folder {want["folder"]!r}: the log {theirs}, the pack {counts}')
    if lines is None: return good
    echo('')
    for display, name, ok, said in verdicts(log, lines, want['folder'] if want else None):
        good = good and ok
        echo(f'{"ok " if ok else "NOT"} {name}: {display!r}: {said}')
    return good


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    sub = ap.add_subparsers(dest='verb', required=True)
    p = sub.add_parser('put')
    p.add_argument('source', type=Path)
    p.add_argument('--old-place', action='store_true', help='into CookedPCConsole\\<Folder> with its old card, as 0.6.0 to 0.7.2 had it')
    p.add_argument('--over', action='store_true', help='copy over a folder of the same name, as a player copying a newer version does')
    p.add_argument('--hash', action='store_true', help='note CookedPCConsole by SHA-256 (minutes)')
    f = sub.add_parser('first-mission')
    f.add_argument('map', nargs='?')
    f.add_argument('--off', action='store_true')
    t = sub.add_parser('take')
    for s in (p, f, t): s.add_argument('--game', type=Path, required=True, help='the lab copy')
    r = sub.add_parser('read')
    r.add_argument('log', type=Path)
    r.add_argument('--pack', type=Path, help='the pack\'s pack.json or its XComLWRMapPacks.ini')
    r.add_argument('--json', action='store_true')
    args = ap.parse_args(argv)
    try:
        if args.verb == 'put': put(args.source, args.game, over=args.over, hashed=args.hash, old_place=args.old_place)
        elif args.verb == 'first-mission':
            if not args.off and not args.map: ap.error('first-mission wants a map, or --off')
            first_mission(args.game, args.map, off=args.off)
        elif args.verb == 'take': return 0 if take(args.game) else 1
        else:
            log = read_log(args.log.read_text(encoding='utf-16' if args.log.read_bytes()[:2] in (b'\xff\xfe', b'\xfe\xff') else 'latin-1'))
            if args.json:
                print(json.dumps(log, indent=1))
                return 0
            good = report(log, map_lines_of(args.pack) if args.pack else None, expected(args.pack) if args.pack else None)
            return 0 if good else 1
    except (TestError, pack_lines.LineError, OSError, ValueError) as error:
        print(f'pack_test: {error}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
