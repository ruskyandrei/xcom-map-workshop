"""Effects and sounds in the library (private/plans/done/effects-and-sounds-plan.md, Part E, stage FX4): each donor
map's effects (Emitter actors) and ambient sounds as recipes the Add panel can place in another map, the kinds the
panel sorts them into, and what keeps one from being placed.

A **recipe** is what makes two placed actors the same thing to place: an effect's class, particle system, saved
instance parameters, scale, component offset and starting state; a sound's class, cue (its path when the cue is an
asset others play; its node classes and waves when it is the sound's own), node values and starting state. `key` is
its hash, so an effect placed the same way in two maps is one entry. Two recipes of one system are two entries (a
steam turned up is not the steam as it is), and two cues that reach one wave are two sounds.

What is not offered, and why (an entry's `reason`): an actor its level doesn't list, one that rides on another (it
moves with that actor), an effect that plays no particle system, and the landing's actors (Long War's landing
mutator takes out every actor made like the landing's when a battle loads: F-120). The streams' effects are a
mission's own and are not scanned: the donors are the base maps.

Kinds come from the system's or the wave's name (KINDS): for the panel's filter only, never to hide an entry (an
effect matching no rule is Other). An effect whose particles play a sound in the game (effect_sounds: the fires'
crackle, the birds' calls) has a sound kind as well (sound_kind), so the panel lists it under Sounds too.

Lens flares (LensFlareSource actors) are listed the same way since stage FX6b: a flare's recipe is its class, its
flare template, its colour and its scale, its name its template's, and all of them are one kind (FLARE_KIND). One
that names no template, or rides on another actor, is not offered.
"""
import hashlib
import json
import re

RECIPE_VERSION = 1
# an effect's kind, from its system's package and name: the first rule that matches wins
EFFECT_KINDS = (
    ('Nature', r'firefl|moth|(?<![a-z])rats?(?![a-z])|bird|pigeon|crow|sparrow|seagull|owl(?![a-z])|squirrel|'
               r'(?<![a-z])fl(y|ies)(?![a-z])|leaf|leaves|petal|flower|snow|cloud|(?<![a-z])fish'),
    ('Fire', r'fire|flame|ember|burn|spark|torch|candle|plasma'),
    ('Light beams and glows', r'light|beam|glow|blink|lamp|cone|flash|searchlight|projector|police|traffic|alarm'),
    ('Smoke and steam', r'smoke|steam|vapou?r|fog|mist|incense|exhaust|dust'),
    ('Water', r'water|drip|rain|splash|foam|puddle|fountain|stream|fluid|goop|(?<![a-z])dam(?![a-z])|spray|spout'),
    ('Alien', r'alien|holo|nanobot|psi|stasis|power_core|chryssalid|battleship|ufo|ethereal|globe'),
    ('Wreckage and trash', r'trash|paper|debris|destruct|wreck|rope|cloth|tarp|rock'),
)
# a sound's kind, from its wave's package and name (an effect's that plays one, from the wave its particles play:
# sound_kind); piece_categories.js lists the same labels in the same order
SOUND_KINDS = (
    ('Fire', r'fire|flame|burn|crackl'),
    ('Music and voices', r'muzak|music|radio|store|shop|pizza|fastfood|coffee|bank|liquor|voice|crowd'),
    ('Engines', r'engine|idle|chopper|carsteam|flyby'),
    ('Alien', r'alien|ufo|stasis|psi|plasma|gollop|hyperwave|exalt|powersource|navmodule|examtable|cover'),
    ('Nature and weather', r'stream|fountain|hydrant|geyser|wind|tarp|rain|water|bird|cricket|forest|cemetery|crow|'
                           r'pigeon|gull|flapping|splash|damgush|damvalve'),
    ('Machines', r'hum|machine|air|condition|fluorescent|dryer|wash|freezer|lab|generator|tv|static|tone|spark|'
                 r'laundromat|fog'),
)
OTHER = 'Other'
FLARE_KIND = 'Lens flare'       # every lens flare's kind: the panel has one filter for them


def kind_of(kind, path):
    """The panel's kind of an effect (its system's path) or a sound (its first wave's path, or its cue's); a lens
    flare's is FLARE_KIND whatever its template."""
    if kind == 'flare':
        return FLARE_KIND
    text = (path or '').casefold().replace('.', '_')
    for label, pattern in EFFECT_KINDS if kind == 'effect' else SOUND_KINDS:
        if re.search(pattern, text):
            return label
    return OTHER


def short(path):
    return str(path or '').rsplit('.', 1)[-1]


def recipe(record):
    """The recipe of one export 28 record (effects_metadata.describe's): the fields that make two placed actors the
    same thing to place, as a dict that sorts and hashes the same every time."""
    if record['kind'] == 'effect':
        return dict(v=RECIPE_VERSION, kind='effect', actorClass=record['actorClass'], system=record.get('template'),
                    parameters=record.get('parameters') or [], scale=[round(float(v), 4) for v in record['scale']],
                    componentPose=record.get('componentPose'), startsOn=record.get('startsOn'))
    if record['kind'] == 'flare':
        colour = record.get('colour')
        return dict(v=RECIPE_VERSION, kind='flare', actorClass=record['actorClass'], template=record.get('template'),
                    colour=[round(float(v), 4) for v in colour] if colour else None,
                    scale=[round(float(v), 4) for v in record.get('scale') or [1.0, 1.0, 1.0]])
    cue = record.get('cue') or {}
    return dict(v=RECIPE_VERSION, kind='sound', actorClass=record['actorClass'],
                cue=None if cue.get('private') else cue.get('path'), nodes=record.get('nodes'),
                waves=[w.split('|', 1)[1] for w in record.get('waves') or []],
                values={k: (round(v, 4) if isinstance(v, float) else v) for k, v in (record.get('values') or {}).items()},
                startsOn=record.get('startsOn'))


def recipe_key(record):
    """The recipe's hash: 16 hex digits, as the library's mesh recipes."""
    return hashlib.sha256(json.dumps(recipe(record), sort_keys=True, default=str).encode()).hexdigest()[:16]


def blocked(record):
    """Why a record can't be placed in another map, or None (the module notes)."""
    if record.get('stream'):
        return 'it is a mission stream\'s own'
    if record.get('landingActor') or record.get('landingRole'):
        return ('it is one of the landing\'s actors, which Long War\'s landing mutator takes out when a battle loads, '
                'copies and all')
    if not record.get('can', {}).get('copy'):
        return (record.get('why') or {}).get('copy') or 'the map\'s data says it can\'t be copied'
    return None


def name_of(record, systems=None):
    """What the panel calls it: the system's short name (Steam_Small), the first wave's (CarPickupIdle), else the
    cue's or the actor's; a lens flare's template's (LF_Alien_Ambient_A)."""
    if record['kind'] in ('effect', 'flare'):
        return short(record.get('template')) or short(record['actor'])
    waves = record.get('waves') or []
    if waves:
        return short(waves[0].split('|', 1)[1])
    return short((record.get('cue') or {}).get('path')) or short(record['actor'])


def kind_path(record):
    """The path a record's kind is read from."""
    if record['kind'] in ('effect', 'flare'):
        return record.get('template')
    waves = record.get('waves') or []
    return waves[0].split('|', 1)[1] if waves else (record.get('cue') or {}).get('path')


def effect_sounds(system):
    """What an effect's particle system plays in the game (its record's `sounds`: effects_metadata.particle_sounds),
    as a library entry says it: [dict(cue, waves (paths), loops, radiusMin, radiusMax, most)], the cues that reach a
    wave only."""
    return [dict(cue=s['cue'], waves=[w.split('|', 1)[1] for w in s['waves']], loops=s['loops'],
                 radiusMin=s['radiusMin'] if s['attenuate'] is not False else None,
                 radiusMax=s['radiusMax'] if s['attenuate'] is not False else None, most=s['most'])
            for s in (system or {}).get('sounds') or [] if s.get('waves')]


def sound_kind(sounds):
    """The sound kind an effect that plays a sound is listed under too (the Add panel's Sounds: Fire for the fires that
    crackle): its first sound's, from its first wave's path, else None (effect_sounds' records)."""
    if not sounds:
        return None
    return kind_of('sound', sounds[0]['waves'][0] if sounds[0]['waves'] else sounds[0]['cue'])
