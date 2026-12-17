"""Read-only record inventory for the independent-map tests. Run with --game <install> [--imported <folder>].

Prints JSON to stdout. Keep local results private. The review categories say what needs testing before a
display or family change. They are neither permission to build nor a claim about the game's campaign.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build  # noqa: E402
import installs  # noqa: E402
import map_sources  # noqa: E402
import maplist  # noqa: E402
import mapsini  # noqa: E402
import missions  # noqa: E402
import outputnames  # noqa: E402
import pack_lines  # noqa: E402
import pictures  # noqa: E402
import settings  # noqa: E402

ORDINARY = ('Abduction', 'TerrorSite', 'CaptureAndHold', 'CovertOpsExtraction')
NAMED = {n.lower() for n in (*missions.NAMED_MAPS, *missions.COUNCIL_BY_MAP)}


def review(line, flavour, info=None):
    """Evidence on the selected source line, before Build forces bInRotation=False for Play."""
    kind = missions.kind_key(line)
    display = mapsini.field(line, 'DisplayName')
    name, family = (mapsini.field(line, key) for key in ('Name', 'MapFamily'))
    info = info or installs.base_mission(line.encode('latin-1'))
    if not all((name, display, family)) or kind not in missions.KINDS:
        return 'unknown', 'missing identity or unknown mission'
    if info.get('firstMission'):
        return 'protected', 'first mission'
    if (mapsini.unquoted(line, 'bInRotation') or '').lower() not in ('true', 'false'):
        return 'unknown', 'rotation'
    if family in missions.COUNCIL_BY_MAP and 'councilType' in missions.kind(kind)['lines']:
        return 'protected', 'council family'
    if kind == 'Special/Bomb':
        if flavour != 'lwr':
            return 'protected', 'additional bomb unavailable'
        return 'review', 'bomb marker and LWR mutator'
    if info['byName']:
        return 'protected', 'requested by display'
    if kind in ('ExaltRaid', 'Special', 'Final', 'AlienBase', 'HQAssault'):
        return 'protected', 'scripted mission'
    if any(key.lower() in NAMED for key in (name, family)):
        return 'review', 'named dependency'
    if missions.matched(display) or 'Exalt Headquarters Assault' in display:
        return 'review', 'matched display text'
    if kind in ('Crash', 'LandedUFO'):
        ship = mapsini.unquoted(line, 'ShipType')
        if ship in missions.UFO_TYPES or (flavour == 'lwr' and ship in ('10', '11', '12', '13', '14')):
            return 'review', 'UFO spelling'
        return 'unknown', 'unrecognised ship'
    if kind not in ORDINARY:
        return 'unknown', 'other mission'
    if mapsini.unquoted(line, 'ShipType') != 'eShip_None' or mapsini.unquoted(line, 'CouncilType') != 'eFCMType_None':
        return 'unknown', 'unexpected ship or council type'
    return 'candidate', 'ordinary rotation record'


def inspect_record(line, flavour, imported=False):
    """Read the evidence through the same parsers as Build, Play, campaign install and LWR pack export."""
    info = installs.base_mission(line.encode('latin-1'))
    display = mapsini.field(line, 'DisplayName')
    base = mapsini.field(line, 'Name')
    category, why = review(line, flavour, info)
    intro = build.intro_stream(line, base if imported else None)
    result = dict(kind=missions.kind_key(line), family=mapsini.field(line, 'MapFamily'), display=display,
                  suffix=missions.record_words(display)[1], ship=mapsini.unquoted(line, 'ShipType'),
                  markers=[marker for marker, _ in missions.matched(display)],
                  inRotation=info['inRotation'], byName=info['byName'], bareName=mapsini.bare_map(line),
                  streams=mapsini.slot_streams(line), intro=intro, ownIntro=bool(intro and not build.intro_kind(intro)),
                  category=category, reason=why)
    try:
        record = pack_lines.parse_record(line)
        if not record or record.kind != 'Maps':
            raise pack_lines.LineError('not a map record')
        fields = pack_lines.map_line(record.fields)
        result['packKey'] = [fields['DisplayName'].lower(), fields['ShipType']]
        if pack_lines.unknown_keys(record):
            result.update(category='unknown', reason='unrecognised pack fields')
    except pack_lines.LineError as error:
        result.update(category='unknown', reason=str(error))
    return result


def inspect_map(lines, flavour, origin, output):
    """Rows in project order, with the template for added missions and a hypothetical set of intro copies.

    The copy names are potential names only. Whether a copy is needed depends on the package's intro switches.
    No package is modified or built. The variant here keeps every available mission and makes no edits.
    """
    base = mapsini.field(lines[0], 'Name')
    imported = origin == 'imported'
    records = build.base_records(lines, base)
    template = records.index(build.template_record(records))
    own = base if imported else None
    copies = {s: outputnames.copy_name(s, output, own) for s in build.intro_streams(records, own)}
    rows = [dict(inspect_record(line, flavour, imported), index=i) for i, line in enumerate(records)]
    kinds = Counter(row['kind'] for row in rows)
    for row in rows:
        if row['category'] == 'candidate':
            if origin != 'live':
                row.update(category='review', reason=origin + ' source')
            elif kinds[row['kind']] > 1:
                row.update(category='review', reason='multiple records of one kind')
    result = dict(base=base, origin=origin, template=template, records=rows, introCopies=copies)
    tail = ' |0' if any(row['suffix'] for row in rows) else ''
    try:
        config = build.config_lines(records, None, None, base, output, None, dict(tail=tail), intros=copies)
    except build.BuildError as error:
        result['configError'] = str(error)
        return result
    for record, ids in zip(config['maps'], config['recordMissions']):
        for i in ids:
            rows[i].update(variantDisplay=mapsini.field(record, 'DisplayName'), aliases=ids,
                           variantStreams=mapsini.slot_streams(record))
    return result


def inventory(game, imported=None):
    """Include the editor's switched-off exceptions separately from live records and imported maps."""
    flavour = settings.game_kind(game)
    text = installs.maps_text(game)
    live = {(mapsini.field(line, 'Name') or '').casefold() for line in maplist.live_records(text)}
    grouped = defaultdict(list)
    for line in maplist.records(text):
        grouped[(mapsini.field(line, 'Name') or '').casefold()].append(line)
    missing = len(grouped.pop('', []))
    sources = [(lines, 'live' if key in live else 'switched-off') for key, lines in grouped.items()]
    unresolved = []
    for name, entry in map_sources.library(imported).items():
        if name.casefold() in grouped:
            continue
        lines = entry['records']
        if not lines or not all(installs.same_map(mapsini.field(line, 'Name'), name) and
                                line.lstrip().startswith('Maps=(') for line in lines):
            unresolved.append(name)
            continue
        sources.append((lines, 'imported'))
    result = []
    for lines, origin in sources:
        entry = inspect_map(lines, flavour, origin, 'ExampleOutput')
        name = entry['base']
        library = imported if origin == 'imported' else None
        entry.update(landingZones=len(map_sources.landing_zones_of(game, library, name)),
                     miniMods=len(map_sources.mini_mods_of(game, library, name)),
                     pictureLibrary=pictures.base_library(settings.game_cooked(game), name))
        result.append(entry)
    return dict(flavour=flavour, missingName=missing, unresolvedImports=unresolved, maps=result, counts={
        origin: Counter(r['category'] for m in result if m['origin'] == origin for r in m['records'])
        for origin in ('live', 'switched-off', 'imported')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', type=Path, required=True)
    parser.add_argument('--imported', type=Path)
    args = parser.parse_args()
    if not settings.is_game(args.game):
        parser.error('choose a game folder')
    print(json.dumps(inventory(args.game, args.imported), indent=2))
