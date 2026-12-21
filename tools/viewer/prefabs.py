"""The prefab library on disk (private/plans/done/prefab-library-plan.md, 5.6 and stage P1).

A prefab is one JSON file in the prefabs folder (the `prefabs` setting; by default a `prefabs` folder beside the
projects), named after the prefab and kept as projects are (projects.py): atomic saves, a revision check, the
revision before in `.workshop\\<id>\\prefab.prev.json`. Beside it there the page keeps the prefab's picture
(`picture.png`). A deleted prefab is moved to `.workshop\\deleted\\`, not erased. A tool's import or picture can name
what the library's prefab must be as it is written (`require`, projects.conditions), checked in the store's lock.

The file holds references, places and numbers only, never game data, so it can be passed on. A file from elsewhere
is not trusted: `validate` checks the whole document (schema and version, every key known, counts capped, every name
matched against a pattern, every number finite and in range) before it is stored, and the page shows names as text
only. Every later editor reads schema 1 (plan D11).

    { "schema": "xcom-map-workshop/prefab", "schemaVersion": 1, "id", "name", "revision", "created", "savedAt",
      "floor": { "tiles": [8, 6] },
      "pieces": [ a project's added records in prefab space: { actor, from, components, location, rotation, prefab,
                  partner, tinted?, recipe?, flags?, generated?, blasts?, breaksFurther? } (schema 4: a piece made
                  from numbers, `generated`, and a broken copy's `blasts`, as a project's records have them)
                  | { actor, template: {kind: "cover", version}, cover, location,
                  rotation } | { actor, template: {kind: "spot" | "point", version}, light, location, rotation }
                  | { actor, template: {kind: "ladder", version}, ladder: {type, height}, location, rotation } (schema
                  9: an invisible ladder, as a project's added record has it)
                  | { actor, kind: "effect" | "sound", from, location, rotation, effect? | sound? } (schema 3: a copy
                  of a map's effect or ambient sound, with the values a project's record has)
                  | { actor, kind: "flare", from, location, rotation } (schema 3 too, since stage FX6b: a copy of a
                  map's lens flare; it has no values) ],
      "groups": [ { id, breakTogether?, members: [ {added} | {group} | {building} ] } ],
      "buildings": [ { id, name, kind, floors: [ { boxes: [[x0, y0, z0, x1, y1, z1]] } ] } ],
      "donors": [ { package, sha256? } ], "mission": null }

Prefab space is the tile grid: the origin is a tile corner at ground level, x and y across, z up, game units.
"""
import hashlib
import math
from pathlib import Path
import re
import sys
import threading
import time
import uuid

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
import atomic_files  # noqa: E402
from projects import ID, SHA256, ProjectError, ProjectStore, check_paint, conditions, file_stem  # noqa: E402

paths.use('editor')
# the values an effect's or a sound's record carries, and a light's: the compiler's families' own tables, which the
# Build checks a placed prefab's records against
from effect_edits import EFFECT_VALUE_KEYS  # noqa: E402
from light_edits import LIGHT_KEYS  # noqa: E402
# an invisible ladder's animations and the most height a record holds: the compiler's (its ladder family's)
from ladder_edits import LADDER_MAX, LADDER_TYPES  # noqa: E402
from piece_durability import MAX_DURABILITY, valid_durability  # noqa: E402

SCHEMA = 'xcom-map-workshop/prefab'
# 2: a copied piece's flags (`flags`; piece flags plan). 3: effects and sounds (pieces with a `kind`; the effects and
# sounds plan, stage FX6a; a lens flare is one more `kind` since stage FX6b, with no values object: an editor of
# before FX6b says it doesn't know the kind). 4: a piece made from numbers (`generated`: a drawn wall, floor or roof, or
# ground shape) and a broken copy's `blasts` and `breaksFurther` (review finding 6). 5: a building's floors as the
# cursor's (`buildings[].cursorFloors`; the building cursor floors plan: an editor of before it says the prefab is
# newer rather than refusing the key). 6: a copied prop built already broken (`state`: "damaged" or "destroyed", as a
# project's added record has it; the broken props plan, S21). 7: a copied piece sized or mirrored (`sizeBy`: [x, y,
# z], as a project's added record has it; the size tool plan). 8: a made floor or roof that breaks in battle
# (`generated.breaksInBattle`; the holding floors plan, B2: left out, it holds) and a made wall with no posts at its
# joints (`generated.posts` false; the plan's Part D, D9: left out, it has them). 9: an invisible ladder (a piece of
# `template` {kind: 'ladder', version} with `ladder` {type, height}). 10 adds per-piece durability. 11: a placed model
# of the user's assets (a piece's `generated` of kind `model`, held to asset_refs.model_problem; the asset library plan,
# 7.1): its `from` is only a hint, so its map is no donor the prefab needs. 12: game materials named on a made
# piece's zones (made_materials.py, the compiler's rule; the asset library plan, 11.1); a prefab of 11 reads as it did.
# 12 also takes, before its first release, a placed model's `durability` (its shape as any piece's; whether the model
# breaks is its asset's to say: asset_breaks.py; the asset library plan, 32.3): a prefab written before has none and
# reads and builds as it did.
# 13 adds surfacePaint on a made ground piece, beside generated.
SCHEMA_VERSION = 13
READ_VERSIONS = tuple(range(1, SCHEMA_VERSION + 1))
STATES = ('damaged', 'destroyed')
EFFECT_KINDS = ('effect', 'sound', 'flare')
MAX_PARAMETERS = 64
FLAG_ROLES = ('walking', 'cover', 'sight', 'floor', 'mouse')
TOP_KEYS = {'schema', 'schemaVersion', 'id', 'name', 'revision', 'created', 'savedAt', 'floor', 'pieces', 'groups',
            'buildings', 'donors', 'mission'}
MAX_PIECES, MAX_GROUPS, MAX_BUILDINGS, MAX_DONORS, MAX_COMPONENTS, MAX_BOXES, MAX_FLOORS = 5000, 2000, 200, 200, 64, 64, 10
# A field this editor doesn't know (a newer editor's) is kept when its value is small: a number, true or false, null,
# a string of up to UNKNOWN_TEXT characters, or a list of up to UNKNOWN_LIST such values; at most UNKNOWN_FIELDS of
# them in one record. Anything larger or nested is refused: the file is not trusted.
UNKNOWN_TEXT, UNKNOWN_LIST, UNKNOWN_FIELDS = 200, 16, 8
MAX_TILES = 512
MAX_PICTURE = 1 << 20
# What library.piece asks of a map's and an actor's name, and what the exporter gives components and link tags.
PACKAGE = re.compile(r'[A-Za-z_][A-Za-z0-9_-]{0,79}')
ACTOR = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,119}(\.[A-Za-z_][A-Za-z0-9_]{0,119}){0,3}')
COMPONENT = re.compile(r'[A-Za-z_][A-Za-z0-9_.]{0,199}')
TAG = re.compile(r'[A-Za-z0-9_.:|-]{1,200}')
KEY = re.compile(r'[A-Za-z0-9_-]{1,64}')
WORD = re.compile(r'[A-Za-z][A-Za-z0-9_]{0,31}')
PNG = b'\x89PNG\r\n\x1a\n'
LIGHT_KINDS = ('spot', 'point')
BUILDING_KINDS = ('building', 'ufo')
# A piece made from numbers (`generated`): its kind, and the most its numbers hold. What they mean is the compiler's to
# check (made_edits.MadeEdits.generated_valid, which the Build and Test in game run): here they are numbers, words and
# short texts in records and lists, at most MADE_DEPTH deep and MADE_VALUES in all. A blast list is made_blasts.py's
# shape.
MADE_KINDS = ('fracWall', 'fracSlab', 'ground', 'shell', 'model')
MADE_DEPTH, MADE_VALUES, MAX_BLASTS = 6, 4096, 64
# a made shape's numbers (the made shells plan, 3.3, decision D16) are deeper and larger: they are held to the shape's
# own limits, the ones the compiler holds them to (tools/bake/made_shell.py LIMITS, limits_problem), so a project and a
# prefab never disagree about a shape; here, as data, at most SHELL_DEPTH deep and SHELL_NODES records, lists and
# values in all
SHELL_DEPTH, SHELL_NODES = 11, 4 * 32768


def bad(message):
    return ProjectError(422, 'This prefab file can\'t be used: ' + message)


def number(value, limit, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or abs(value) > limit:
        raise bad(f'{what} is not a number in range.')
    return value


def whole(value, low, high, what):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise bad(f'{what} is not a whole number from {low} to {high}.')
    return value


def triple(value, limit, what):
    if not isinstance(value, list) or len(value) != 3: raise bad(f'{what} is not three numbers.')
    for v in value: number(v, limit, what)


def named(value, pattern, what):
    if not isinstance(value, str) or not pattern.fullmatch(value): raise bad(f'{what} is not a name this editor takes.')
    return value


def small(value, inner=False):
    """Whether an unknown field's value may be carried (UNKNOWN_TEXT, UNKNOWN_LIST)."""
    if value is None or isinstance(value, bool):
        return True
    if isinstance(value, (int, float)):
        return math.isfinite(value)
    if isinstance(value, str):
        return len(value) <= UNKNOWN_TEXT
    return not inner and isinstance(value, list) and len(value) <= UNKNOWN_LIST and all(small(v, True) for v in value)


_SEEN = threading.local()      # validate(): the unknown fields met on the way, by name


def carried(value, known, what):
    """The fields of record `value` this editor doesn't know: noted when they are small enough to carry, refused
    otherwise."""
    unknown = sorted(str(k) for k in set(value) - set(known))
    large = [k for k in unknown if not isinstance(k, str) or not WORD.fullmatch(k) or not small(value[k])]
    if large or len(unknown) > UNKNOWN_FIELDS:
        raise bad(f'{what} has {", ".join(map(repr, (large or unknown)[:4]))}, which this editor doesn\'t know and '
                  'can\'t carry (a newer editor\'s field is kept only when its value is small).')
    if unknown and getattr(_SEEN, 'fields', None) is not None:
        _SEEN.fields.update(unknown)


def record(value, required, optional, what, strict=False):
    """`strict`: a record whose fields the compiler takes exactly (a template, a light's or a cover's values, a
    source, a recipe): an unknown field there is refused, small or not."""
    if not isinstance(value, dict): raise bad(f'{what} is not a record.')
    missing = [k for k in required if k not in value]
    if missing: raise bad(f'{what} lacks {", ".join(missing)}.')
    unknown = sorted(map(str, set(value) - set(required) - set(optional)))
    if strict and unknown: raise bad(f'{what} has {", ".join(map(repr, unknown[:4]))}, which this editor doesn\'t know.')
    carried(value, (*required, *optional), what)
    return value


def made_values(value, what, budget, depth=0, most=None, text=UNKNOWN_TEXT):
    """A made piece's numbers as data only: records with word keys, lists, finite numbers in range, true or false, and
    texts of up to UNKNOWN_TEXT characters (`text`), at most MADE_DEPTH (`most`) deep and MADE_VALUES values in all
    (`budget`, a list of one count)."""
    most = MADE_DEPTH if most is None else most
    budget[0] -= 1
    if budget[0] < 0 or depth > most: raise bad(f'{what} holds too much.')
    if isinstance(value, dict):
        for k, v in value.items():
            if not isinstance(k, str) or not WORD.fullmatch(k): raise bad(f'{what} has a field this editor can\'t take.')
            made_values(v, what, budget, depth + 1, most, text)
    elif isinstance(value, list):
        for v in value: made_values(v, what, budget, depth + 1, most, text)
    elif isinstance(value, str):
        if len(value) > text or not value.isprintable(): raise bad(f'{what} has a text this editor can\'t take.')
    elif not isinstance(value, bool):
        number(value, 2 ** 31, what)      # (a rock's seed reaches 2^31: ground.js ROCK_SEEDS)


def check_shell(g, what):
    """A made shape's request, refused exactly where the compiler leaves its record out (made_edits.shell_problem, which
    the compiler's check asks: its version, the shape's limits, its longest text, no blasts, no cut, its numbers as the
    Build checks them; review finding 12), a refusal naming the limit or the shape's reason. Then data only (made_values'
    rules, SHELL_DEPTH deep, SHELL_NODES in all, texts up to made_edits.SHELL_TEXT). Its other top-level fields are kept:
    the compiler drops them with a note, as it does a project's."""
    if not isinstance(g.get('shell'), dict): raise bad(f'{what} is a made shape with no numbers.')
    import made_edits
    problem = made_edits.shell_problem(g)
    if problem:
        code, words, fields = problem
        if code == 'shell-limit':
            raise bad(f'{what} is a made shape over its limits: {words} ({fields["limit"]}).')
        raise bad(f'{what} is a made shape the Build can\'t make: {words}.')
    made_values(g, f'{what}\'s made numbers', [SHELL_NODES], most=SHELL_DEPTH, text=made_edits.SHELL_TEXT)


def check_blasts(blasts, what):
    """A broken piece's blasts (a copy's `blasts`, a made piece's own): [{at: [x, y, z], radius}], one to MAX_BLASTS."""
    listed(blasts, MAX_BLASTS, what, 1)
    for b in blasts:
        record(b, ('at', 'radius'), (), what, True)
        triple(b['at'], 1e6, what)
        number(b['radius'], 1e6, what)


def check_made(piece, what):
    """A copied piece's made numbers and blasts (schema 4): `generated` {kind, version, ...} of a kind this editor makes,
    `blasts` on a copy that isn't made from numbers, `breaksFurther` true and with blasts, `breaksInBattle` (schema 8)
    true, `posts` (schema 8 too) false; a made shape's request held to the compiler's own rules (check_shell)."""
    if isinstance(piece.get('generated'), dict) and piece['generated'].get('kind') == 'shell':
        # (a made shape's request: refused where the compiler leaves it out, kept where it takes it: check_shell)
        check_shell(piece['generated'], what)
    elif isinstance(piece.get('generated'), dict) and piece['generated'].get('kind') == 'model':
        # (a placed model of the user's assets, schema 11: the one check every side asks, asset_refs.model_problem; a
        # valid reference to an asset this library lacks is kept, the Build leaving the piece out with its reason)
        import asset_refs
        problem = asset_refs.model_problem(piece['generated'])
        if problem: raise bad(f'{what} is a model the Build can\'t place: {problem[1]}.')
    elif 'generated' in piece:
        g = record(piece['generated'], ('kind', 'version'), ('wall', 'slab', 'ground', 'shell', 'blasts', 'breaksFurther', 'breaksInBattle',
                                                             'posts'),
                   f'{what}\'s made numbers', True)
        if g['kind'] not in MADE_KINDS: raise bad(f'{what} is made from numbers of a kind this editor doesn\'t know.')
        whole(g['version'], 1, 1000, f'{what}\'s made numbers\' version')
        made_values(g, f'{what}\'s made numbers', [MADE_VALUES])
        if 'blasts' in g: check_blasts(g['blasts'], f'{what}\'s blasts')
        if g.get('breaksFurther', True) is not True: raise bad(f'{what}\'s breaksFurther is not true.')
        if g.get('breaksInBattle', True) is not True: raise bad(f'{what}\'s breaksInBattle is not true.')
        if g.get('posts', False) is not False: raise bad(f'{what}\'s posts is not false.')
        # (game materials named on its zones, schema 12: made_materials.problem, the compiler's rule; a zone the Build
        # leaves to its look's own material, refused by fitness or missing, is kept)
        import made_materials
        zones = made_materials.problem(g)
        if zones: raise bad(f'{what}\'s materials: {zones[1]}.')
    if 'blasts' in piece:
        if 'generated' in piece: raise bad(f'{what} is made from numbers: its blasts go in them.')
        check_blasts(piece['blasts'], f'{what}\'s blasts')
    if 'breaksFurther' in piece and (piece['breaksFurther'] is not True or 'blasts' not in piece):
        raise bad(f'{what}\'s breaksFurther is not true with blasts.')


def listed(value, most, what, least=0):
    if not isinstance(value, list) or not least <= len(value) <= most:
        raise bad(f'{what} is not a list of {least} to {most}.')
    return value


def check_schema(document, writing=False):
    """A prefab of a schema this editor reads; `writing` (a save): of the schema it writes (projects.check_schema)."""
    if not isinstance(document, dict) or document.get('schema') != SCHEMA:
        raise ProjectError(422, 'This is not an XCOM Map Workshop prefab.')
    version = document.get('schemaVersion')
    if writing and version in READ_VERSIONS and version != SCHEMA_VERSION:
        raise ProjectError(409, f'This page is older than the editor\'s server: it saves prefab schema {version}, the '
                                f'server writes schema {SCHEMA_VERSION}. Reload the page and save again.',
                           schemaVersion=version, stale=True)
    if version not in READ_VERSIONS:
        raise ProjectError(409, f'This prefab was saved with prefab schema {version!r}; this editor reads schema '
                                f'{", ".join(map(str, READ_VERSIONS))}. A newer editor is needed to open it.',
                           schemaVersion=version)


def check_values(values, kind, what):
    """An effect's or a sound's values, as a project's record carries them (effect_edits.EffectEdits.effect_values
    judges them against the effect they are set on; here only their shape)."""
    record(values, (), EFFECT_VALUE_KEYS[kind], what, True)
    if not isinstance(values.get('startsOn', True), bool): raise bad(f'{what}: startsOn is not true or false.')
    if values.get('follow', 'auto') not in ('none', 'auto'): raise bad(f'{what}: follow is not none or auto.')
    if 'scale' in values and number(values['scale'], 1e4, f'{what}\'s size') <= 0: raise bad(f'{what}\'s size is not over 0.')
    for key in ('radiusMin', 'radiusMax'):
        if key in values and number(values[key], 1e7, f'{what}\'s {key}') < 0: raise bad(f'{what}\'s {key} is negative.')
    for key in ('volume', 'pitch'):
        if key not in values: continue
        if not isinstance(values[key], list) or len(values[key]) != 2: raise bad(f'{what}\'s {key} is not two numbers.')
        for v in values[key]: number(v, 1e4, f'{what}\'s {key}')
    for k, p in enumerate(listed(values.get('parameters', []), MAX_PARAMETERS, f'{what}\'s parameters')):
        p = record(p, ('name', 'value'), ('type',), f'{what}\'s parameter {k + 1}', True)
        named(p['name'], COMPONENT, f'{what}\'s parameter name')
        if 'type' in p: named(p['type'], WORD, f'{what}\'s parameter type')
        value = p['value']
        if isinstance(value, list):
            if len(value) not in (3, 4): raise bad(f'{what}\'s parameter {p["name"]} is not a number, three or four.')
            for v in value: number(v, 1e9, f'{what}\'s parameter {p["name"]}')
        else:
            number(value, 1e9, f'{what}\'s parameter {p["name"]}')


def check_piece(piece, what):
    if not isinstance(piece, dict): raise bad(f'{what} is not a record.')
    if 'durability' in piece and ('kind' in piece or 'template' in piece):
        raise bad(f'{what} has no durability setting.')
    if 'kind' in piece and 'template' not in piece:
        # an effect, an ambient sound or a lens flare: a copy of a map's own, with its values at most (a flare has none)
        kind = piece['kind']
        if kind not in EFFECT_KINDS:
            raise bad(f'{what} is of a kind this editor doesn\'t know ({str(kind)[:40]}).')
        record(piece, ('actor', 'kind', 'from', 'location', 'rotation'), (kind,) if kind in EFFECT_VALUE_KEYS else (), what, True)
        source = record(piece['from'], ('package', 'level', 'actor'), (), f'{what}\'s source', True)
        named(source['package'], PACKAGE, f'{what}\'s map')
        if source['level'] != 'base': raise bad(f'{what} is not of a map\'s own level.')
        named(source['actor'], ACTOR, f'{what}\'s source actor')
        if kind in piece: check_values(piece[kind], kind, f'{what}\'s values')
    elif 'template' in piece:
        template = record(piece['template'], ('kind', 'version'), (), f'{what}\'s template', True)
        kind = named(template['kind'], WORD, f'{what}\'s template kind')
        whole(template['version'], 1, 1000, f'{what}\'s template version')
        if kind == 'cover':
            record(piece, ('actor', 'template', 'cover', 'location', 'rotation'), (), what)
            # whole tiles (older), or units as the handles size it (compiler.cover_shape: a floor has no heights)
            if isinstance(piece['cover'], dict) and 'size' in piece['cover']:
                cover = record(piece['cover'], ('type', 'size'), ('heights',), f'{what}\'s cover', True)
                for key in ('size', 'heights'):
                    if key not in cover: continue
                    if not isinstance(cover[key], list) or len(cover[key]) != 2: raise bad(f'{what}\'s cover {key} is not two numbers.')
                    for v in cover[key]: number(v, 1e5, f'{what}\'s cover {key}')
            else:
                cover = record(piece['cover'], ('width', 'length', 'type', 'height'), (), f'{what}\'s cover', True)
                for key in ('width', 'length', 'height'): whole(cover[key], 1, 64, f'{what}\'s {key}')
            named(cover['type'], WORD, f'{what}\'s cover type')
        elif kind == 'ladder':
            # an invisible ladder (schema 9): its animation and its height, as the compiler takes them (whether it climbs
            # is the compiler's, where it is placed)
            record(piece, ('actor', 'template', 'ladder', 'location', 'rotation'), (), what)
            # (the fields other pieces have, which the compiler refuses on an invisible ladder)
            others = [k for k in ('from', 'components', 'cover', 'light', 'flags', 'sizeBy', 'state', 'blasts',
                                  'breaksFurther', 'generated', 'prefab', 'partner', 'tinted', 'hidesWithFloor') if k in piece]
            if others: raise bad(f'{what} is an invisible ladder, which has no {", ".join(others)}.')
            ladder = record(piece['ladder'], ('type', 'height'), (), f'{what}\'s ladder', True)
            if ladder['type'] not in LADDER_TYPES:
                raise bad(f'{what}\'s animation is not {", ".join(LADDER_TYPES)}.')
            if number(ladder['height'], LADDER_MAX, f'{what}\'s height') <= 0: raise bad(f'{what}\'s height is not over 0.')
        elif kind in LIGHT_KINDS:
            record(piece, ('actor', 'template', 'light', 'location', 'rotation'), (), what)
            # (a point light has no cones)
            keys = LIGHT_KEYS if kind == 'spot' else tuple(k for k in LIGHT_KEYS if not k.endswith('ConeAngle'))
            light = record(piece['light'], keys, (), f'{what}\'s light', True)
            colour = light['color']
            if not isinstance(colour, list) or len(colour) != 3: raise bad(f'{what}\'s colour is not three numbers.')
            for c in colour: whole(c, 0, 255, f'{what}\'s colour')
            for key in keys[1:-1]:
                if number(light[key], 1e6, f'{what}\'s {key}') < 0: raise bad(f'{what}\'s {key} is negative.')
            if not isinstance(light['enabled'], bool): raise bad(f'{what}\'s enabled is not true or false.')
        else:
            raise bad(f'{what} is made from a recipe this editor doesn\'t know ({kind}).')
    else:
        record(piece, ('actor', 'from', 'components', 'location', 'rotation'),
               ('prefab', 'partner', 'tinted', 'recipe', 'flags', 'generated', 'blasts', 'breaksFurther', 'hidesWithFloor',
                'state', 'sizeBy', 'durability', 'surfacePaint'), what)
        # (listed with its building's floor though it collides with nothing: true or absent, as a project's; F-148)
        if piece.get('hidesWithFloor', True) is not True: raise bad(f'{what}\'s hidesWithFloor is not true.')
        # (built already broken: damaged or destroyed, as a project's; whether the piece has that look is the compiler's)
        if 'state' in piece and piece['state'] not in STATES: raise bad(f'{what}\'s state is not damaged or destroyed.')
        # (a placed model built broken, stage B3: destroyed, its wreck alone or nothing, as a project's; whether its asset
        # breaks is the compiler's to say, which a prefab's file can't know)
        if 'state' in piece and 'generated' in piece and not (isinstance(piece['generated'], dict)
                                                              and piece['generated'].get('kind') == 'model'):
            raise bad(f'{what} is made from numbers: it has no state.')
        if 'state' in piece and isinstance(piece.get('generated'), dict) and piece['state'] != 'destroyed':
            raise bad(f'{what} is a placed model, built whole or broken (destroyed): it has no damaged look.')
        # (sized or mirrored, the size tool plan: three numbers over the actor's own scale, none zero, as a project's;
        # never on a piece made from numbers, which keeps sizes of its own)
        if 'sizeBy' in piece:
            size = piece['sizeBy']
            if not isinstance(size, list) or len(size) != 3: raise bad(f"{what}'s size is not three numbers.")
            for v in size:
                if round(number(v, 1e4, f"{what}'s size"), 6) == 0: raise bad(f"{what}'s size is zero on an axis.")
            if 'generated' in piece: raise bad(f'{what} is made from numbers: it is not sized this way.')
        check_made(piece, what)
        if 'durability' in piece:
            # (a placed model's: its shape only. Whether its asset breaks is its asset's to say, which a prefab's file
            # can't know: on one that stays whole the compiler and the checks warn, never refuse; stage B1)
            if 'generated' in piece and piece['generated']['kind'] not in ('fracWall', 'fracSlab', 'model'):
                raise bad(f'{what} has no durability setting.')
            if not valid_durability(piece['durability']):
                raise bad(f"{what}'s durability must be indestructible or whole HP from 1 to {MAX_DURABILITY}.")
        source = record(piece['from'], ('package', 'level', 'actor'), (), f'{what}\'s source', True)
        named(source['package'], PACKAGE, f'{what}\'s map')
        if source['level'] != 'base': raise bad(f'{what} is not a piece of a map\'s own level.')
        named(source['actor'], ACTOR, f'{what}\'s source actor')
        components = listed(piece['components'], MAX_COMPONENTS, f'{what}\'s components', 1)
        for c in components: named(c, COMPONENT, f'{what}\'s component')
        if len(set(components)) != len(components): raise bad(f'{what} names a component twice.')
        if piece.get('prefab') is not None: named(piece['prefab'], TAG, f'{what}\'s link')
        if piece.get('partner') is not None: named(piece['partner'], ACTOR, f'{what}\'s partner')
        if not isinstance(piece.get('tinted', False), bool): raise bad(f'{what}\'s tinted is not true or false.')
        if 'flags' in piece:
            # its flags (piece flags plan): known roles, each strictly true or false, never empty
            flags = piece['flags']
            if not isinstance(flags, dict) or not flags or any(k not in FLAG_ROLES for k in flags) \
                    or any(not isinstance(v, bool) for v in flags.values()):
                raise bad(f'{what}\'s flags are not walking, cover, sight, floor and mouse, each true or false.')
        if 'recipe' in piece:
            recipe = record(piece['recipe'], ('key', 'name'), ('member',), f'{what}\'s recipe', True)
            named(recipe['key'], KEY, f'{what}\'s recipe key')
            if 'member' in recipe: named(recipe['member'], KEY, f'{what}\'s member recipe key')
            if not isinstance(recipe['name'], str) or len(recipe['name']) > 200: raise bad(f'{what}\'s recipe name is too long.')
    named(piece['actor'], ACTOR, f'{what}\'s name')
    triple(piece['location'], 1e6, f'{what}\'s location')
    triple(piece['rotation'], 2 ** 31, f'{what}\'s rotation')


def recover_sources(document, index, read):
    """Propose exact recipe replacements while preserving the prefab's actor identities and edits."""
    # (an effect or a sound has no recipe to match by: it stays as saved)
    # (nor a placed model, whose `from` is a hint only: schema 11)
    pieces = [p for p in document['pieces'] if p.get('from') and 'kind' not in p
              and (p.get('generated') or {}).get('kind') != 'model']
    donors = {d['package'].casefold(): d for d in document.get('donors', [])}
    entries = {e['key']: e for e in (index or {}).get('entries', []) if e['placeable']}
    records, healthy, changes, reasons = {}, set(), {}, {}

    def actor_path(name):
        return name if '.' in name else 'TheWorld.PersistentLevel.' + name

    def source_record(source):
        key = source['package'].casefold(), actor_path(source['actor'])
        if key not in records:
            try:
                records[key] = read(dict(source, actor=key[1].rsplit('.', 1)[-1]))
            except (ProjectError, OSError, ValueError, KeyError):
                records[key] = None
        return records[key]

    def components(record, actor):
        return sorted(o['component'] for o in record['objects'] if o['actor'] == actor)

    def shape(actor, parts):
        family = lambda path: re.sub(r'_\d+$', '', path.rsplit('.', 1)[-1])
        return family(actor), sorted(map(family, parts))

    groups = {}
    for p in pieces:
        source, name = p['from'], p['actor']
        package = source['package'].casefold()
        record = source_record(source)
        recipe = p.get('recipe')
        expected = donors.get(package, {}).get('sha256')
        current = (record.get('recipes') or {}).get(actor_path(source['actor']), {}) if record else {}
        if (record and (expected is None or expected == record['source']['sha256']) and
                (not recipe or record.get('key') == recipe['key']) and
                (not recipe or not recipe.get('member') or current.get('member') == recipe['member']) and
                components(record, actor_path(source['actor'])) == sorted(p['components'])):
            healthy.add(name)
        if not recipe:
            if name not in healthy:
                reasons[name] = 'No recipe was saved for this piece.'
            continue
        link = p.get('prefab') or min(name, p.get('partner') or name)
        groups.setdefault((package, recipe['key'], link), []).append(p)

    proposals = []
    for (package, key, _), group in groups.items():
        if all(p['actor'] in healthy for p in group):
            continue
        sources = [p['from'] for p in group]
        entry = entries.get(key)
        if entry:
            sources.append(entry['source'])
        for source in sources:
            record = source_record(source)
            if not record or record.get('key') != key:
                continue
            recipes = record.get('recipes') or {}
            if len(recipes) != len(group):
                continue  # recover a complete assembly together
            plan = {}
            for p in group:
                same_package = record['source']['package'].casefold() == package
                original = actor_path(p['from']['actor'])
                matches = [a for a, recipe in recipes.items()
                           if (not p['recipe'].get('member') or recipe.get('member') == p['recipe']['member'])
                           and shape(original, p['components']) == shape(a, components(record, a))]
                if same_package and original in matches:
                    matches = [original]
                if len(matches) != 1:
                    break
                actor = matches[0]
                plan[p['actor']] = (dict(p, **{'from': dict(package=record['source']['package'], level='base', actor=actor)},
                                          components=components(record, actor), recipe=recipes[actor]), record['source']['sha256'])
            if len(plan) == len(group) and len({p['from']['actor'] for p, _ in plan.values()}) == len(group):
                proposals.append(plan)
                break
        else:
            for p in group:
                if p['actor'] not in healthy:
                    reasons[p['actor']] = ('No unambiguous recipe match in the catalogue.' if index else
                                           'Scan the All maps catalogue to look for this recipe.')

    # A saved donor hash covers every reference to that package. Refresh it only if none of its old references remain.
    while proposals:
        proposed = {name: update for plan in proposals for name, update in plan.items()}
        kept = {p['from']['package'].casefold() for p in document['pieces'] if p.get('from') and p['actor'] not in proposed}
        blocked = {key for p, digest in proposed.values() if (key := p['from']['package'].casefold()) in kept
                   and donors.get(key, {}).get('sha256') not in (None, digest)}
        if not blocked:
            changes = proposed
            break
        for plan in proposals[:]:
            if any(p['from']['package'].casefold() in blocked for p, _ in plan.values()):
                for name in plan:
                    if name not in healthy:
                        reasons[name] = 'Other pieces still refer to an older version of this donor.'
                proposals.remove(plan)

    recovered = []
    for p in document['pieces']:
        if p['actor'] in changes:
            p, digest = changes[p['actor']]
            package = p['from']['package']
            donors[package.casefold()] = dict(package=package, sha256=digest)
        recovered.append(p)
    used = {p['from']['package'].casefold() for p in recovered if p.get('from')}
    return dict(document=dict(document, pieces=recovered, donors=[donors[k] for k in sorted(used & donors.keys())]),
                repaired=sorted(changes), unresolved=[dict(actor=a, reason=reasons[a]) for a in sorted(reasons)])


def validate(document, prefab_id):
    """Everything the server can check of a prefab without the game's maps: the whole document. Gives the names of
    the fields it carries without knowing them (a newer editor's; `carried`), sorted."""
    _SEEN.fields = set()
    try:
        _validate(document, prefab_id)
        return sorted(_SEEN.fields)
    finally:
        _SEEN.fields = None


def _validate(document, prefab_id):
    check_schema(document)
    check_paint(document, 'pieces', 13)
    carried(document, TOP_KEYS, 'it')
    if document.get('id') != prefab_id: raise ProjectError(422, 'The document belongs to another prefab.')
    name = document.get('name')
    if not isinstance(name, str) or not name.strip() or len(name) > 120:
        raise ProjectError(422, 'A prefab needs a name of 1 to 120 characters.')
    if any(ord(c) < 32 for c in name): raise bad('its name has control characters.')
    for key in ('created', 'savedAt'):
        if document.get(key) is not None and (not isinstance(document[key], str) or len(document[key]) > 40):
            raise bad(f'its {key} is not a time.')
    if document.get('revision') is not None: whole(document['revision'], 0, 10 ** 9, 'its revision')
    floor = record(document.get('floor'), ('tiles',), (), 'its floor')
    tiles = listed(floor['tiles'], 2, 'its floor\'s tiles', 2)
    for v in tiles: whole(v, 1, MAX_TILES, 'its floor\'s size')
    if document.get('mission') is not None: raise bad('it carries a mission, which this editor doesn\'t read yet.')

    actors = set()
    for k, piece in enumerate(listed(document.get('pieces'), MAX_PIECES, 'its pieces')):
        check_piece(piece, f'piece {k + 1}')
        if piece['actor'] in actors: raise bad(f'two pieces are called {piece["actor"]}.')
        actors.add(piece['actor'])
    for piece in document['pieces']:
        if 'kind' not in piece and piece.get('partner') is not None and piece['partner'] not in actors:
            raise bad(f'{piece["actor"]} names a partner that is not in the prefab.')

    buildings = set()
    for k, building in enumerate(listed(document.get('buildings', []), MAX_BUILDINGS, 'its buildings')):
        what = f'building {k + 1}'
        record(building, ('id', 'floors'), ('name', 'kind', 'cursorFloors'), what)
        named(building['id'], KEY, f'{what}\'s id')
        if building['id'] in buildings: raise bad('two buildings have one id.')
        buildings.add(building['id'])
        label = building.get('name', '')
        if not isinstance(label, str) or len(label) > 120 or any(ord(c) < 32 for c in label): raise bad(f'{what}\'s name is not a name.')
        if building.get('kind', 'building') not in BUILDING_KINDS: raise bad(f'{what} is of a kind this editor doesn\'t know.')
        if not isinstance(building.get('cursorFloors', False), bool): raise bad(f'{what}\'s cursorFloors is not true or false.')
        for floor in listed(building['floors'], MAX_FLOORS, f'{what}\'s floors', 1):
            record(floor, ('boxes',), (), f'{what}\'s floor')
            for box in listed(floor['boxes'], MAX_BOXES, f'{what}\'s boxes', 1):
                if not isinstance(box, list) or len(box) != 6: raise bad(f'{what} has a box that is not six numbers.')
                for v in box: number(v, 1e6, f'{what}\'s box')
                if any(box[i + 3] - box[i] < 1 for i in range(3)): raise bad(f'{what} has a box with no size.')

    ids = set()
    groups = listed(document.get('groups', []), MAX_GROUPS, 'its groups')
    for k, group in enumerate(groups):
        record(group, ('id', 'members'), ('breakTogether', 'locked'), f'group {k + 1}')
        named(group['id'], KEY, f'group {k + 1}\'s id')
        if group['id'] in ids: raise bad('two groups have one id.')
        ids.add(group['id'])
        for flag in ('breakTogether', 'locked'):
            if not isinstance(group.get(flag, False), bool): raise bad(f'group {k + 1}\'s {flag} is not true or false.')
    held = set()
    for k, group in enumerate(groups):
        what = f'group {k + 1}'
        for member in listed(group['members'], MAX_PIECES, f'{what}\'s members', 2):
            if not isinstance(member, dict) or len(member) != 1 or next(iter(member)) not in ('added', 'group', 'building'):
                raise bad(f'{what} has a member that is not a piece, a group or a building of the prefab.')
            kind, value = next(iter(member.items()))
            known = dict(added=actors, group=ids, building=buildings)[kind]
            if not isinstance(value, str) or value not in known or (kind == 'group' and value == group['id']):
                raise bad(f'{what} names a member the prefab doesn\'t have.')
            if (kind, value) in held: raise bad(f'{what} holds a member another group holds.')
            held.add((kind, value))
    # no group inside itself, however far down
    parent = {m['group']: g['id'] for g in groups for m in g['members'] if 'group' in m}
    for start in parent:
        seen, at = set(), start
        while at in parent:
            if at in seen: raise bad('its groups hold each other in a loop.')
            seen.add(at); at = parent[at]

    packages = set()
    for k, donor in enumerate(listed(document.get('donors', []), MAX_DONORS, 'its maps')):
        record(donor, ('package',), ('sha256',), f'map {k + 1}')
        named(donor['package'], PACKAGE, f'map {k + 1}\'s name')
        if 'sha256' in donor and not (isinstance(donor['sha256'], str) and SHA256.fullmatch(donor['sha256'])):
            raise bad(f'map {k + 1}\'s hash is not a SHA-256.')
        if donor['package'].lower() in packages: raise bad('a map is listed twice.')
        packages.add(donor['package'].lower())


class PrefabStore(ProjectStore):
    schema, noun, prev = SCHEMA, 'prefab', 'prefab.prev.json'

    def check_draft_paint(self, state, project_id):
        if isinstance(state, dict):
            check_paint(state.get('document'), 'pieces', 13)

    def save_recovery(self, prefab_id, state):
        """Working coordinates, not a normalized library save; larger work can be recovered for repair. A page
        session's own draft (`owner`), kept as projects keep theirs (ProjectStore.save_recovery): one based on an older
        revision than the saved one is kept too, and answered as stale."""
        record(state, ('baseRevision', 'document', 'envelope', 'nextSerial'), ('owner',), 'recovery', True)
        whole(state['baseRevision'], 0, 10 ** 9, 'recovery revision')
        whole(state['nextSerial'], 0, 10 ** 9, 'recovery serial')
        document = state['document']
        if not isinstance(document, dict): raise bad('recovery has no document.')
        validate(dict(document, floor=dict(tiles=[1, 1])), prefab_id)
        envelope = state['envelope']
        if envelope is not None:
            listed(envelope, 6, 'recovery envelope', 6)
            for value in envelope: number(value, 1e6, 'recovery envelope')
            if any(envelope[k] > envelope[k + 3] for k in range(3)): raise bad('recovery envelope is reversed.')
        return super().save_recovery(prefab_id, state)

    def check(self, document):
        check_schema(document)

    def readable(self, document):
        return True

    def live(self, summary):
        """A cached summary with whether the prefab's picture is kept brought up to date."""
        return dict(summary, picture=self.picture_path(summary['id']).is_file())

    def list_with_sources(self, library):
        """Check saved package names once per listing against the sources placement can read. The All maps
        index can lag behind an import or removal. Leave availability unknown if the install cannot be read."""
        from library_donors import donors
        rows = self.list()
        if library is None:
            return rows
        available = set()
        if any(row.get('maps') for row in rows):
            try:
                available = {name.lower() for name, _, _ in donors(library.install(), library.imported)}
            except (ProjectError, OSError, ValueError):
                return rows
        for row in rows:
            if 'maps' in row:
                row['missingMaps'] = [name for name in row['maps'] if name.lower() not in available]
        return rows

    def _pictures(self, prefab_id, document, current, current_path, picture_from):
        return {}       # (a prefab's picture is the page's drawing: save_picture)

    def validate(self, document, prefab_id, writing=True):
        """The whole document checked: for a save (`writing`) of the schema this editor writes; for a read (placing a
        prefab, its size, recovering its pieces) of any schema it reads, since a file saved by an earlier editor keeps
        its schema until it is saved again."""
        if writing: check_schema(document, writing=True)
        validate(document, prefab_id)

    def load(self, prefab_id):
        """The prefab, checked whole: a file put in the folder by hand is trusted no more than an imported one."""
        document = super().load(prefab_id)
        validate(document, prefab_id)
        return document

    def summary(self, path, document):
        pieces = [p for p in document.get('pieces') if isinstance(p, dict)] if isinstance(document.get('pieces'), list) else []
        lights = sum(1 for p in pieces if isinstance(p.get('template'), dict) and p['template'].get('kind') in LIGHT_KINDS)
        floor = document.get('floor') if isinstance(document.get('floor'), dict) else {}
        effects, sounds, flares = (sum(1 for p in pieces if 'template' not in p and p.get('kind') == kind)
                                   for kind in EFFECT_KINDS)
        summary = dict(id=document['id'], name=document.get('name'), file=path.name, revision=document.get('revision'),
                    savedAt=document.get('savedAt'), pieces=len(pieces) - lights - effects - sounds - flares, lights=lights,
                    effects=effects, sounds=sounds, flares=flares,
                    buildings=len(document['buildings']) if isinstance(document.get('buildings'), list) else 0,
                    tiles=floor.get('tiles'),
                    maps=sorted({str(d.get('package')) for d in (document.get('donors') if isinstance(document.get('donors'), list) else [])
                                 if isinstance(d, dict)}),
                    picture=self.picture_path(document['id']).is_file())
        try:
            unknown = validate(document, document['id'])
            if unknown: summary['unknownFields'] = unknown
            from prefab_bounds import measure
            size = measure(document)
            if size['warnings']: summary['largeSize'] = size['warnings']
            if size['tall']: summary['tall'] = True
        except ProjectError:
            pass  # Loading reports malformed manually dropped files in full.
        return summary

    # ------------------------------------------------------------------ the picture the page draws of a prefab
    def picture_path(self, prefab_id):
        return self.state(prefab_id) / 'picture.png'

    def save_picture(self, prefab_id, data, require=None):
        """The picture the page drew of the prefab, kept as it is sent. `require` (a tool's conditional write,
        projects.conditions): the prefab's revision, the picture kept before it and its drafts, checked in the lock
        before it is written and said back as `required`."""
        if not data.startswith(PNG) or len(data) > MAX_PICTURE: raise ProjectError(422, 'A prefab\'s picture is a PNG of up to 1 MB.')
        if require is not None: conditions(require)
        with self.lock:
            path = self._find(prefab_id)
            if path is None: raise ProjectError(404, 'No such prefab.')
            required = self.require(prefab_id, require, self._read(path)) if require is not None else None
            atomic_files.write_bytes(self._state_folder(prefab_id) / 'picture.png', data)
        if required is None: return dict(ok=True)
        return dict(ok=True, sha256=hashlib.sha256(data).hexdigest(), required=required)

    # ------------------------------------------------------------------ deleting, and files from elsewhere
    def delete(self, prefab_id):
        """The prefab's file moved to .workshop\\deleted\\ (kept, not erased); its picture and previous revision go."""
        with self.lock:
            path = self._find(prefab_id)
            if path is None: raise ProjectError(404, 'No such prefab.')
            kept = self.root / '.workshop' / 'deleted'
            self._state_folder(prefab_id)       # makes .workshop, hidden
            kept.mkdir(parents=True, exist_ok=True)
            target = kept / f'{path.stem} {time.strftime("%Y-%m-%d %H%M%S")}{path.suffix}'
            for n in range(2, 100):
                if not target.exists(): break
                target = kept / f'{path.stem} {time.strftime("%Y-%m-%d %H%M%S")} ({n}){path.suffix}'
            atomic_files.replace(path, target)
            state = self.state(prefab_id)
            for draft, _ in self._drafts(prefab_id): draft.unlink(missing_ok=True)
            for name in ('picture.png', self.prev): (state / name).unlink(missing_ok=True)
            try: state.rmdir()
            except OSError: pass
            self.paths.pop(prefab_id, None)
            return dict(ok=True, kept=str(target))

    def import_file(self, document, clash=None, expected=None, require=None):
        """A prefab file from elsewhere, checked whole and stored. One whose id the library has already is refused
        (409, with `clash`: the one here) unless `clash` says what to do: 'replace' saves it over that one as its
        next revision, 'copy' stores it as a new prefab with an id of its own. A replace names the revision it
        replaces (`expected`, the one the user was shown: review finding 4); one saved since is refused as a clash
        again, with its revision now. `require` (a tool's conditional write, projects.conditions): what the library's
        prefab of that id must be as the file is stored (its revision, 0 when there must be none; its kept picture;
        no drafts), checked in the lock before anything else and said back as `required`, so a replace never lands on
        a prefab that went or was saved, drawn or drafted since it was reviewed."""
        if clash == 'replace' and (not isinstance(expected, int) or isinstance(expected, bool) or expected < 0):
            raise ProjectError(400, 'Say which revision of the prefab the file replaces (expectedRevision).')
        if not isinstance(document, dict): raise ProjectError(422, 'This is not an XCOM Map Workshop prefab.')
        check_schema(document)
        prefab_id = document.get('id')
        if not isinstance(prefab_id, str) or not ID.fullmatch(prefab_id): raise bad('it has no valid id.')
        validate(document, prefab_id)
        if require is not None: conditions(require)
        # (an older schema's file is a newer one's too: stored as the schema this editor writes)
        document = {k: v for k, v in document.items() if k not in ('revision', 'savedAt')}
        document['schemaVersion'] = SCHEMA_VERSION
        with self.lock:
            path = self._find(prefab_id)
            here = self._read(path) if path else None
            checked = dict(required=self.require(prefab_id, require, here)) if require is not None else {}
            here_clash = dict(id=prefab_id, name=here.get('name'), revision=here.get('revision'), savedAt=here.get('savedAt')) \
                if isinstance(here, dict) else None
            if here is None:
                return dict(self.save(prefab_id, document, 0), id=prefab_id, name=document['name'], **checked)
            if clash == 'replace':
                if here.get('revision', 0) != expected:
                    raise ProjectError(409, f'The library\'s “{here.get("name")}” was saved again since (revision '
                                            f'{here.get("revision")}).', clash=here_clash, changed=True)
                document['created'] = here.get('created') or document.get('created')
                return dict(self.save(prefab_id, document, expected), id=prefab_id, name=document['name'], replaced=True, **checked)
            if clash == 'copy':
                new_id = str(uuid.uuid4())
                names = {str(p.get('name')).lower() for p in self.list()}
                name = base = (document['name'][:110] + ' (imported)')
                for n in range(2, 1000):
                    if name.lower() not in names: break
                    name = f'{base} {n}'
                document = dict(document, id=new_id, name=name)
                document.pop('created', None)
                return dict(self.save(new_id, document, 0), id=new_id, name=name, copied=True, **checked)
            raise ProjectError(409, f'The library already has this prefab, as “{here.get("name")}” (revision {here.get("revision")}).',
                               clash=here_clash)


__all__ = ['SCHEMA', 'SCHEMA_VERSION', 'PrefabStore', 'validate', 'file_stem']
