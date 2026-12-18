"""Game-facing identity for the selected mission records, shared by the editor, compiler, Build and agents.

A saved project still identifies its source by map and hash. The optional mapIdentity policy controls only
the output family's name, displayed mission labels and optional borrowing. The installer owns rotation.
"""
from collections import Counter
import hashlib
from pathlib import Path
import re
import sys

import maplist
import mapsini
import missions
import council_pairs

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import paths  # noqa: E402
paths.use('upk')
import pack_lines  # noqa: E402

VERSION = 1
ORDINARY = ('Abduction', 'TerrorSite', 'CaptureAndHold', 'CovertOpsExtraction')
INHERIT = ('borrowPicture', 'includeMiniMods')
_NAMED = {name.lower(): name for name in (*missions.NAMED_MAPS, *missions.COUNCIL_BY_MAP, *maplist.SWITCHED_OFF)}
_TITLE = re.compile(r"[A-Za-z0-9 .'-]{1,48}")
# A user-supplied name must not introduce a ship, a raid or a special marker (F-141 and F-247).
_RESERVED = tuple(marker for marker, _ in missions.DISPLAY_MARKERS) + (
    'Exalt Headquarters Assault', 'Small Scout', 'Large Scout', 'Crashed Destroyer', 'Abductor',
    'Supply Ship', 'Crashed Overseer', 'Battleship')
# Other LWR ships and alternate names checked by RebalanceMutator.PreMissionLaunched and OnBattleDone.
# Only check these on UFO missions, with the same significant spaces as the script.
_OTHER_SHIPS = ('Crashed Fighter', ' Raider', ' Harvester ', ' Terror Ship ', 'Landed Transport',
                'Landed Terrorship', ' Assault Carrier')
_AREA_ERROR = 'Choose an Area of Operations from 0 to 9, or omit loadoutArea to keep the original.'


def valid_loadout_area(value):
    """XGChooseSquadUI reads one digit at the end of the display name."""
    return type(value) is int and 0 <= value <= 9


def with_loadout_area(display, loadout_area):
    """Change only the trailing area code. Automatic preserves the exact existing name."""
    if loadout_area is None:
        return display
    if not valid_loadout_area(loadout_area):
        raise ValueError(_AREA_ERROR)
    return re.sub(r'\s*\|\d+\s*\Z', '', display).rstrip() + f' |{loadout_area}'


def _reserved(text):
    return next((word for word in _RESERVED if word.lower() in text.lower()), None)


def problem(identity, *, blank=False):
    """Structural error for a saved setting, or None. Choosing missions is a separate, reversible edit."""
    if identity is None:
        return 'New map needs an independent map identity.' if blank else None
    if not isinstance(identity, dict) or identity.get('mode') != 'independent':
        return 'mapIdentity.mode must be "independent". Remove mapIdentity to keep the original family.'
    if set(identity) - {'mode', 'title', *INHERIT}:
        return 'mapIdentity has an unknown field.'
    for key in INHERIT:
        if key in identity and identity[key] is not True:
            return f'mapIdentity.{key} must be true or omitted.'
    if 'title' in identity:
        title = identity['title']
        if (not isinstance(title, str) or not _TITLE.fullmatch(title)
                or title != title.strip() or not re.search('[A-Za-z0-9]', title)):
            return ('A legacy mapIdentity.title must contain 1 to 48 letters A-Z, digits, spaces, periods, '
                    'apostrophes or hyphens. Include a letter or digit and remove leading or trailing spaces.')
        if word := _reserved(title):
            return f'The saved mapIdentity.title contains "{word}", which the game reserves for mission names.'
    return None


def document_problem(document):
    """Check a saved policy and its source without depending on a particular game install."""
    blank = 'blankBase' in document
    if not blank and 'mapIdentity' not in document and 'loadoutArea' not in document:
        return None
    version = document.get('schemaVersion')
    if isinstance(version, bool) or not isinstance(version, int) or version < 21:
        return 'Map identity, New map and Area of Operations require project schema 21 or later.'
    if 'loadoutArea' in document and not valid_loadout_area(document['loadoutArea']):
        return _AREA_ERROR
    if 'mapIdentity' in document and document['mapIdentity'] is None:
        return 'A variant must omit mapIdentity.'
    if why := problem(document.get('mapIdentity'), blank=blank):
        return why
    if blank:
        import new_map
        return new_map.problem(document['blankBase'], document.get('source'))
    return None


def same_binding(document, manifest):
    """May this project still use that build? Older edits can be played, but a changed identity needs a rebuild."""
    if not isinstance(document, dict) or not isinstance(manifest, dict):
        return False
    project, output = manifest.get('project'), document.get('output')
    if (not isinstance(project, dict) or not isinstance(output, dict)
            or not document.get('id') or document['id'] != project.get('id')
            or not manifest.get('variant') or manifest['variant'] != output.get('shipAs')):
        return False
    if sorted(council_pairs.selected(document.get('missions'))) != sorted(council_pairs.built(manifest.get('config'))):
        return False
    if 'loadoutArea' in manifest and not valid_loadout_area(manifest['loadoutArea']):
        return False
    for field in ('mapIdentity', 'blankBase', 'loadoutArea'):
        if (field in document) != (field in manifest) or document.get(field) != manifest.get(field):
            return False
    if 'mapIdentity' not in document and 'blankBase' not in document and 'loadoutArea' not in document:
        return True       # legacy variants need no additional metadata
    saved, built = document.get('source'), manifest.get('source')
    return (isinstance(saved, dict) and isinstance(built, dict) and document_problem(document) is None
            and all(saved.get(key) and saved[key] == built.get(key) for key in ('map', 'sha256')))


def entries(records, selected, council=()):
    """Build's order. A retained record has an integer ID, and an added mission has a kind ID."""
    if not isinstance(selected, list):
        return [dict(record=i) for i in range(len(records))]
    valid = [e for e in selected if missions.valid_entry(e, len(records), council)]
    picked = sorted({e['record'] for e in valid if 'record' in e})
    added = {e['kind']: e for e in valid if 'kind' in e}
    return [dict(record=i) for i in picked] + [added[k] for k in (*missions.ADDED_KINDS, *council) if k in added]


def variant_name(source, entry, output, tail):
    """Existing variant spelling for a retained mission or an added one made from its template (F-247)."""
    display = mapsini.field(source, 'DisplayName') or ''
    if 'record' in entry or entry.get('kind') in council_pairs.KINDS:
        return missions.variant_display(display, output, tail=tail)
    fallback = (mapsini.unquoted(source, 'MissionType') != mapsini.FIRST_MISSION
                or (mapsini.unquoted(source, 'CouncilType') or 'eFCMType_None') != 'eFCMType_None')
    words, ending = missions.record_words(display)
    marker = missions.markers('_Bomb' if entry['kind'] == 'Special/Bomb' else '', output)
    text = ', '.join(filter(None, ('' if fallback else words, missions.added_words(entry))))
    return f'{output}{marker} ({text}){ending or tail}'


def _starter_restriction(row, source, lwr):
    """Only generated Abduction templates can supply an independent bomb or UFO record."""
    import installs
    base = installs.base_mission(source.encode('latin-1'))
    if (mapsini.field(source, 'Name').lower() in _NAMED or row['oldFamily'].lower() in _NAMED
            or _reserved(row['sourceDisplay']) or base['byName'] or mapsini.unquoted(source, 'ShipType') != 'eShip_None'
            or mapsini.unquoted(source, 'CouncilType') != 'eFCMType_None'):
        return 'New map needs its original Abduction template without scripted names, ships or council rules.'
    if row['id'] != row['kind']:
        return 'The selected mission does not match the generated record.'
    if row['kind'] == 'Special/Bomb':
        if not lwr:
            return 'Plain Enemy Within cannot select an additional bomb mission.'
        if (row['ship'] != 'eShip_None' or row['council'] != 'eFCMType_Bomb' or row['inRotation']
                or row['markers'] != ['_Bomb'] or row['streams'].count(missions.BOMB_STREAM) != 1):
            return 'The bomb mission needs its Council type, _Bomb marker and Slaughterhouse stream.'
    elif row['ship'] not in missions.UFO_TYPES or row['council'] != 'eFCMType_None':
        return 'Choose a supported UFO type without a Council mission.'
    return None


def _restriction(row, source, lwr, starter):
    """Reject uncertain transformations. Evaluate the mission being emitted, even on a special template."""
    name, family, kind = (mapsini.field(source, 'Name'), row['oldFamily'], row['kind'])
    if not (name and family and row['sourceDisplay']):
        return 'The source record lacks a name, family or display name.'
    try:
        parsed = pack_lines.parse_record(source)
        if not parsed or parsed.kind != 'Maps':
            return 'The source is not a map record.'
        if extra := pack_lines.unknown_keys(parsed):
            return f'The source includes unrecognised fields ({", ".join(extra)}).'
        typed = pack_lines.map_line(parsed.fields)
    except pack_lines.LineError as error:
        return f'The source record cannot be read. {error}'
    if (name, family, row['sourceDisplay']) != (typed['Name'], typed['MapFamily'], typed['DisplayName']):
        return 'The source record contains conflicting identity fields.'
    if any(mapsini.unquoted(source, key) != parsed.fields.get(key) for key in (
            'MissionType', 'CouncilType', 'ShipType', 'bInRotation')):
        return 'The source record contains conflicting mission fields.'
    if (mapsini.unquoted(source, 'bInRotation') or '').lower() not in ('true', 'false'):
        return 'The source record has no readable rotation flag.'
    if starter:
        return _starter_restriction(row, source, lwr)
    if kind == 'Special/Bomb':
        if not lwr:
            return 'Plain Enemy Within cannot select an additional bomb mission.'
        return 'The bomb mission depends on the _Bomb text and the Long War reinforcement rules.'
    if kind in ('Crash', 'LandedUFO'):
        return f'The game reads the UFO type from the displayed words as well as ShipType ({row["ship"] or "missing"}).'
    if kind not in ORDINARY:
        if family in missions.COUNCIL_BY_MAP:
            return f'The game uses the {family} family for {missions.COUNCIL_BY_MAP[family][1]}.'
        return f'The game identity for {kind or "this unknown mission"} cannot be changed safely.'
    if row['ship'] != 'eShip_None' or row['council'] != 'eFCMType_None':
        return 'The mission has an unexpected ship or council type.'
    if isinstance(row['id'], int):
        if row['firstMission']:
            return 'The first campaign mission asks for this display name even when it is in rotation.'
        if not row['inRotation']:
            return 'The game requests this mission by display name or its rotation is unknown.'
        for key in (name, family):
            if known := _NAMED.get(key.lower()):
                return f'{known} has a script that depends on its original map, family or display name.'
        if word := _reserved(row['sourceDisplay']):
            return f'The game looks for "{word}" in the original display name.'
    elif missions.kind_key(source) not in missions.KINDS:
        return 'The added mission would inherit an unrecognised template.'
    return None


def _numbered(records):
    """Disambiguate distinct records of one kind before any filtering. Preserve exact Build aliases."""
    groups, labels = {}, {}
    for index, line in enumerate(records):
        kind = missions.kind_key(line)
        # This is the same line equality the Build uses after renaming a source (including its suffix).
        display = mapsini.field(line, 'DisplayName')
        alias = mapsini.set_field(line, 'DisplayName', missions.variant_display(display, 'Map')) if display else line
        seen = groups.setdefault(kind, {})
        labels[index] = seen.setdefault(alias, len(seen) + 1)
    return labels, groups


def distinct_display(display, label):
    """Build's fallback when two different records would have the same variant name."""
    return re.sub(r'\)( \|\d+)?$', lambda m: ', %s)%s' % (label, m.group(1) or ''), display, count=1)


def collision(plan, lines):
    """Exact display matches matter even when a different ship would keep the pack keys distinct."""
    displays = {(mapsini.field(line, 'DisplayName') or '').lower() for line in maplist.live_records('\n'.join(lines))}
    for row in plan['rows']:
        if row['display'].lower() in displays:
            return f'Another map already uses "{row["display"]}". Choose a different output name.'
    return None


def _row(source, entry, output, tail, number, independent, title, lwr, blank):
    import installs
    kept = 'record' in entry or entry.get('kind') in council_pairs.KINDS
    key = entry['record'] if 'record' in entry else entry['kind']
    line = source if kept else missions.added_record(source, entry)
    kind = missions.kind_key(line)
    label = missions.label(kind)
    family = mapsini.field(line, 'MapFamily')
    source_display = mapsini.field(source, 'DisplayName') or ''
    variant = variant_name(source, entry, output, tail)
    suffix = missions.record_words(source_display)[1] or tail
    info = installs.base_mission(source.encode('latin-1')) if kept else missions.ADDED_KINDS[kind]
    if number > 1:
        label += f' {number}'
    words = ', '.join(filter(None, (title, label)))
    plain = f'{output} ({words}){suffix}'
    starter = blank and not kept and key in ('Special/Bomb', 'Crash', 'LandedUFO')
    display = plain if independent else variant
    if starter:
        display = missions.starter_display(entry, output, title, suffix)
    row = dict(id=key, kind=kind, label=label, sourceDisplay=source_display, oldFamily=family, oldDisplay=variant,
               family=output if independent else family, display=display, ship=mapsini.unquoted(line, 'ShipType'),
               council=mapsini.unquoted(line, 'CouncilType'), suffix=suffix, streams=mapsini.slot_streams(line),
               markers=[m for m, _ in missions.matched(display)],
               inRotation=info['inRotation'] if kept else info['rotation'],
               firstMission=bool(info.get('firstMission')), errors=[])
    if independent:
        if why := _restriction(row, source, lwr, starter):
            row['errors'].append(why)
        # Check names before adding the editor's own required marker or ship words.
        if word := _reserved(plain):
            row['errors'].append(f'The mission name contains the reserved text "{word}". Choose a different output name.')
        if lwr and starter and kind in ('Crash', 'LandedUFO'):
            if ship := next((s for s in _OTHER_SHIPS if s.lower() in plain.lower()), None):
                row['errors'].append(f'The game reads "{ship.strip()}" in this saved mission name as another UFO type. '
                                     'Remove the conflicting UFO mission or use a new project.')
    return row


def _apply_area(row, area, number, overridden, mode, warnings):
    """Apply a uniform suffix only after identifying aliases. Refuse a new collision
    before Build can silently fold two distinct records into one."""
    for field in ('display', 'oldDisplay'):
        row[field] = with_loadout_area(row[field], area)
    row['suffix'] = f' |{area}'
    key = row['kind'], number
    if overridden.setdefault(row['display'].casefold(), key) != key:
        row['errors'].append('This Area of Operations gives two missions the same display name. '
                             'Keep the original areas or choose one of the missions.')
    if (mode == 'replace' and isinstance(row['id'], int) and (row['firstMission'] or not row['inRotation'])
            and missions.record_words(row['sourceDisplay'])[1] != row['suffix']):
        warnings.append(f'{row["label"]} is requested by name. Replace keeps its original Area of Operations.')


def preview(records, output, identity=None, selected=None, *, lwr=False, blank=False, mode='additional', game=None,
            loadout_area=None, council=None):
    """The proposed game records for a single source map. No writes, reservations or package reads.

    records: the install or imported map's lines, in viewer order. output: allocated package stem.
    selected: the project's missions, or None for all source records. Variant is the absent policy.
    """
    independent = identity is not None
    errors, warnings, rows = [], [], []
    result = dict(version=VERSION, mode='independent' if independent else 'variant', output=output,
                  family=output if independent else None, rows=rows, errors=errors, warnings=warnings, ok=False,
                  borrowPicture=not independent, includeMiniMods=not independent)
    if issue := problem(identity, blank=blank):
        errors.append(issue)
        return result
    if loadout_area is not None:
        if not valid_loadout_area(loadout_area):
            errors.append(_AREA_ERROR)
            return result
        if not lwr:
            errors.append('Area of Operations requires Long War Rebalance. Keep the original on plain Enemy Within.')
            return result
        result['loadoutArea'] = loadout_area
    if independent:
        for key in INHERIT:
            result[key] = identity.get(key, False)
        if mode != 'additional':
            errors.append('Independent maps require Additional. They cannot replace the original.')
    if not isinstance(output, str) or not re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,29}', output):
        errors.append('Choose an output package name before checking the game records.')
        return result
    if independent and (output.lower() in _NAMED or output.lower() == 'none'):
        errors.append('This output name is reserved by the game. Save a copy with another name.')
    if not records:
        errors.append('No mission records are available for this map. Check the source and prepare it again.')
        return result
    records = [line.decode('latin-1') if isinstance(line, bytes) else line for line in records]
    if any(not isinstance(line, str) or len(line.splitlines()) != 1 or '\n' in line or '\r' in line for line in records):
        errors.append('Each mission must have one complete source record.')
        return result
    records = sorted(records, key=mapsini.bare_map)
    try:
        result['recordsSha256'] = hashlib.sha256('\n'.join(records).encode('latin-1')).hexdigest()
    except UnicodeEncodeError:
        errors.append('The game cannot read characters in the source mission records.')
        return result
    if council_pairs.selected(selected):
        if independent or blank:
            errors.append('Council missions from another layout need a Variant installed in Replace mode.')
            return result
        if council is None and game is not None:
            import installs
            council = council_pairs.records(mapsini.field(records[0], 'Name'), installs.maps_text(game).splitlines())
    council = council or {}
    if selected is not None and (not isinstance(selected, list) or not selected
                                 or not all(missions.valid_entry(e, len(records), council) for e in selected)):
        errors.append('Choose at least one valid mission and remove any unavailable mission entries.')
        return result
    chosen = entries(records, selected, council)
    if selected is not None and len(chosen) != len(selected):
        errors.append('Select each mission only once.')
    # Only the generated source is fixed. Added missions use that template even if Abduction is unticked.
    if blank and (len(records) != 1 or missions.kind_key(records[0]) != 'Abduction'):
        errors.append('New map needs its original Abduction record as the mission template. Prepare the map again.')
        return result
    if independent and any((mapsini.field(line, 'Name') or '').lower() == output.lower() for line in records):
        errors.append('The independent output must have a different name from the source.')
    template = mapsini.slot_record(records, range(len(records)))
    tail = ' |0' if any(missions.record_words(mapsini.field(r, 'DisplayName'))[1] for r in records) else ''
    labels, groups = _numbered(records)
    seen, displays, ordinals, overridden = {}, set(), Counter(), {}
    for entry in chosen:
        index = entry.get('record', template)
        number = labels[index] if 'record' in entry else len(groups.get(entry['kind'], {})) + 1
        try:
            source = council.get(entry.get('kind'), records[index])
            row = _row(source, entry, output, tail, number, independent, (identity or {}).get('title'), lwr, blank)
            if entry.get('kind') in council:
                row['sourceMap'] = mapsini.field(source, 'Name')
                warnings.append(f"{row['label']} replaces {row['sourceDisplay']} in campaigns. Use Replace.")
        except ValueError as error:
            errors.append(f'Cannot read mission record {index + 1}. {error}')
            continue
        kind, old = row['kind'], row['oldDisplay']
        if (kind, number) not in seen:
            ordinals[kind] += 1
            label = missions.label(kind)
            if ordinals[kind] > 1:
                label += f' {ordinals[kind]}'
            seen[kind, number] = distinct_display(old, label) if old in displays else old
            displays.add(seen[kind, number])
        row['oldDisplay'] = seen[kind, number]
        if not independent:
            row['display'] = row['oldDisplay']
        if loadout_area is not None:
            _apply_area(row, loadout_area, number, overridden, mode, warnings)
        row['sourceIndex'] = None if row.get('sourceMap') else index
        rows.append(row)
        if blank and lwr and kind == 'LandedUFO' and row['ship'] == 'eShip_UFOEthereal':
            warnings.append('LWR has no stock landed Overseer mission. A campaign may never select this map for one.')
        if row['errors']:
            errors.extend(f'{row["label"]} (record {index + 1}). {reason}' for reason in row['errors'])
    if not errors and independent and game is not None:
        import installs
        try:
            if conflict := collision(result, installs.maps_text(game).splitlines()):
                errors.append(conflict)
        except (OSError, ValueError, installs.InstallError):
            errors.append('Cannot check for conflicting mission names. Check DefaultMaps.ini in the selected game.')
    if errors and independent and not blank:
        errors.append('Change the affected missions or switch back to Variant.')
    if rows and not independent:
        result['family'] = rows[0]['family']
    result['ok'] = not errors
    return result
