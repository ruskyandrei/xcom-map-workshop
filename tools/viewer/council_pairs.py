"""Council missions on a second, checked stock layout.

Keep these separate from base record numbers (saved projects) and generic added
kinds. Only the source map's live Council record can supply the script, name,
patches and ship type for a replacement. A project supplies none of that text.
"""
import hashlib

import mapsini
import maplist

ASSAULT = 'Special/Assault'
RESCUE = 'Special/Rescue'
EXTRACTION = 'Special/Extraction'
KINDS = (ASSAULT, RESCUE, EXTRACTION)
DROPSHIP = 'CIN_DropshipIntros'

# Target -> original, {kind: (level, label, brings its own landing)}.
# See EXP-177 for the census. Do not infer compatibility from a suffix.
PAIRS = {
    'URB_ResearchOutpost_EWI': ('URB_ResearchOutpost', {
        ASSAULT: ('URB_ResearchOutpost_Stream', 'Asset Recovery', True),
        RESCUE: ('URB_ResearchOutpost_Rescue', 'Rescue Dr. Marazuki', True),
    }),
    'URB_TruckStop_EWI': ('URB_Truckstop', {
        ASSAULT: ('URB_Truckstop_Stream', 'Asset Recovery', False),
    }),
    'URB_StreetHurricane': ('URB_StreetHurricane_Terror', {
        EXTRACTION: ('URB_StreetHurricane_Stream', 'Council extraction', False),
    }),
    'URB_PierA_Asian': ('URB_PierA', {
        ASSAULT: ('URB_PierA_StreamB', 'Asset Recovery', True),
        RESCUE: ('URB_PierA_Stream', 'Council rescue', True),
    }),
    'URB_CommercialAlley_Terror': ('URB_CommercialAlley', {
        RESCUE: ('URB_CommercialAlley_Stream', 'Council rescue', True),
    }),
}


def pair(base):
    key = base.lower() if isinstance(base, str) else ''
    return next((v for name, v in PAIRS.items() if name.lower() == key), (None, {}))


def selected(entries):
    return [e['kind'] for e in entries if isinstance(e, dict) and e.get('kind') in KINDS] if isinstance(entries, list) else []


def built(config):
    if not isinstance(config, dict):
        return []
    ids = config.get('recordMissions')
    return [key for row in ids if isinstance(row, list) for key in row if key in KINDS] if isinstance(ids, list) else []


def fingerprint(line):
    """Bind the mission to the source settings used to build it, including its exact display and streams."""
    data = line if isinstance(line, bytes) else line.encode('latin-1')
    return hashlib.sha256(data.strip()).hexdigest()


def records(base, lines):
    """Kind -> unique live record. Preserve original whitespace and bytes for Install's undo."""
    source, specs = pair(base)
    if not source:
        return {}
    matches = {}
    for line in lines:
        if not (mapsini.is_record(line) if isinstance(line, bytes) else line.lstrip().startswith('Maps=(')):
            continue
        name = (mapsini.field(line, 'Name') or '').lower()
        key = '/'.join(maplist.record_kind(line))
        if key in specs and name in (source.lower(), base.lower()):
            matches.setdefault(key, []).append(line)
    out = {}
    for kind, found in matches.items():
        if len(found) != 1:
            continue
        line = found[0]
        level = specs[kind][0]
        streams = mapsini.slot_streams(line)
        if ((mapsini.field(line, 'Name') or '').lower() == source.lower()
                and (mapsini.field(line, 'MapFamily') or '').lower() == source.lower()
                and mapsini.field(line, 'DisplayName')
                and mapsini.unquoted(line, 'ShipType') == 'eShip_None'
                and (mapsini.unquoted(line, 'bInRotation') or '').lower() == 'false'
                and [s.lower() for s in streams if not mapsini.is_patch(s)] ==
                [level.lower()] + ([] if kind == RESCUE else [DROPSHIP.lower()])):
            out[kind] = line
    return out


def describe(base, kind, line):
    source, specs = pair(base)
    stream, label, landing = specs[kind]
    return dict(kind=kind, type='Special', group='council', source=source, label=label, landing=landing,
                display=mapsini.field(line, 'DisplayName'), stream=stream,
                streams=[s for s in mapsini.slot_streams(line) if s.lower() != DROPSHIP.lower()])


def choices(path):
    """Additional rows for an installed layout. None are ticked by default."""
    import installs
    if not pair(path.stem)[0]:
        return {}
    ini = path.parent.parent / 'Config' / 'DefaultMaps.ini'
    if not ini.is_file():
        return {}
    game = ini.parents[3] if len(ini.parents) > 3 else None
    text = installs.maps_text(game) if game and installs.config(game, ini.name) == ini else ini.read_text(encoding='latin-1')
    return {key: describe(path.stem, key, line) for key, line in records(path.stem, text.splitlines()).items()
            if all((path.parent / (name + '.upk')).is_file() for name in mapsini.slot_streams(line))}


def rescue_start(landing):
    """An escort starts away from its exit. Keep the prefab's evac marker,
    volume and player start with the scripted exit when the squad moves."""
    return dict(landing, actors=[a for a in landing['actors']
                                if a['role'] == 'point' or a['role'].startswith('soldier')], skyranger=None)


def rope_name(variant):
    return f'CIN_FastropeIntros_Council_{variant}'


def flight(base, kind, variant, intros, custom_rope=False):
    if pair(base)[1][kind][2]:
        return intro_name(variant)
    target = 'CIN_FastropeIntros' if base.lower() == 'urb_truckstop_ewi' else DROPSHIP
    if custom_rope and target == 'CIN_FastropeIntros':
        return rope_name(variant)
    if not (intros or {}).get(target):
        raise ValueError(f'No {target} for {base}. Prepare the map and build again.')
    return intros[target]


def intro_name(variant):
    return f'{DROPSHIP}_Council_{variant}'
