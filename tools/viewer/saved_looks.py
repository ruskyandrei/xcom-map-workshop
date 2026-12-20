"""A saved look (the asset library plan, 12.4, and its section 40: mock 8A; stage M6): a made wall's look-bearing choices
kept as an asset of kind `look` in the user's library (asset_store.py: `looks/<id>.json`, revisioned as models and
materials are), and given to other walls by copying them in. The one rule of what a look keeps: the compiler is never
asked, the page asks the server (look_writes.py), and the map maker reads this module.

What a look keeps is taken by exclusion: every field of the wall's numbers (its request's `wall`, the free form's:
tools/viewer/web/made_free.js) except those LEFT names, each wall's own. So a field a later stage adds to a wall's
numbers (a face's trims, a fragments choice, a zone's own mapping) is kept by a look, and given by it, without a change
here. What a look keeps of a wall, in a record's `choices`:

    look        the base look (absent: the kind's default; a look id; or a donor look {mesh, measure}) and `plain`
    sides       what each face shows and the materials named on its zones (made_materials.py: surface, band, ...)
    materials   the wall's other zones (trim, inside, ...), each {material: {game} | {asset, revision}, mapping?}
    mapping     its texture mapping ({surfaces: {faces: ...}}, uv_mapping.py)
    ...         any other field of the wall's numbers not in LEFT

Materials stay references ({game: path} and {asset, revision}): a look copies no picture. What a wall keeps of its own
(LEFT, and OWN outside its numbers): its place, its size, its cap, its gaps, its break pattern, its flags, its
durability, its group and its name, and what the editor works out where it stands (its joins' ends and posts).

    LEFT                          {field of the wall's numbers: what of the wall it is}: never in a look
    OWN                           the record's and the request's fields outside the numbers: each wall's own
    LookError(code, words)        a request that is not a wall's, or a look that can't be given
    choices_of(generated)         the look a made wall's request shows: its numbers less LEFT
    applied(generated, choices, least=None)   (the wall's request with the look's choices, notes [(code, words)])
    check(document)               the record's own rule (asset_store's validator asks it): a ProjectError 422
    references(choices)           the materials the look names: [(zone, {game} | {asset, revision})]
    words(choices, names=None)    {keeps: [line], leaves: [line]}: what the Save as look window says it keeps and leaves
    base_of(choices)              the base look: {mesh, name, setting, catalogued, plain}
"""
import copy
import json
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
paths.use('bake')
import made_materials  # noqa: E402
import uv_mapping  # noqa: E402

PIECES = ('wall',)          # what a look is saved from; floors, roofs and ground keep their looks' own until a later stage
KIND = 'fracWall'
FREE_VERSION = made_materials.FREE_VERSION[KIND]
# (the wall's numbers' fields a look leaves to each wall: where it stands, how large it is, its gaps, its break pattern,
# and what the editor or the Build works out of where it stands; the words say what of the wall each is)
LEFT = {
    'x0': 'its size', 'x1': 'its size', 'y0': 'its size', 'y1': 'its size', 'z0': 'its size', 'z1': 'its size',
    'tall': 'its size', 'storeys': 'its size', 'height': 'its size',
    'cap': 'its joined cap dimensions',
    'openings': 'its gaps',
    'seed': 'its break pattern',
    'mappingOrigin': 'its place',
    'free': 'its numbers\' form',
    'ends': 'its joins', 'posts': 'its joins', 'whole': 'its joins', 'slotMapping': 'its joins',
}
# (what is outside the wall's numbers: the record's own fields, the request's beside its numbers, and the project's
# groups; none is read by a look)
OWN = {
    'record': ('id', 'actor', 'from', 'components', 'location', 'rotation', 'prefab', 'partner', 'flags', 'durability',
               'tinted', 'hidesWithFloor', 'state', 'sizeBy'),
    'request': ('kind', 'version', 'blasts', 'breaksFurther', 'breaksInBattle', 'posts'),
    'project': ('groups',),
}
LEAVES = ('its size, place, gaps and break pattern: those stay each wall\'s own',
          'its joined cap dimensions, flags, durability, group and name')
DEFAULT_MESH = 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'     # walls.js WALL_LOOKS[0]: a wall naming no look
LOOK_IDS = tuple(look['id'] for look in json.loads(
    (Path(__file__).resolve().parents[1] / 'bake' / 'wall_looks.json').read_text(encoding='utf-8'))['looks'])
THIN = 1e-6
MOST = 4096                 # a look's values in all (asset_store.LOOK_VALUES)


class LookError(ValueError):
    """A request that is not a made wall's, or a look that can't be given to one: its `code` and words."""

    def __init__(self, code, words):
        super().__init__(words)
        self.code = code


def _numbers(generated):
    if not isinstance(generated, dict) or generated.get('kind') != KIND or not isinstance(generated.get('wall'), dict):
        raise LookError('look-piece', 'a look is saved from a made wall, and given to one: this is none')
    return generated['wall']


def choices_of(generated):
    """The look a made wall's request shows (the module's notes): a copy of its numbers less LEFT."""
    numbers = _numbers(generated)
    return {k: copy.deepcopy(v) for k, v in numbers.items() if k not in LEFT}


def is_free(generated):
    """Whether a made wall's request is in the free form (version 5, numbers with free 1), which a look is given to."""
    return (isinstance(generated, dict) and generated.get('version') == FREE_VERSION
            and isinstance(generated.get('wall'), dict) and generated['wall'].get('free') == 1)


def _donor(value):
    """A look value's donor ({mesh, measure}) or None (a look id, absent, malformed)."""
    if isinstance(value, dict) and isinstance(value.get('mesh'), str):
        return value
    return None


def own_mesh(numbers):
    """The donor mesh of the wall's own look (its body): a donor look's, else the default look's."""
    look = _donor(numbers.get('look'))
    return look['mesh'] if look else DEFAULT_MESH


def face_of(numbers, X):
    """What face X shows: (mesh of the look it shows, the side). A face naming the wall's own look shows its own."""
    value = made_materials.face_base((numbers.get('sides') or {}).get(X) if isinstance(numbers.get('sides'), dict) else None, X)
    if value in ('A', 'B'):
        return own_mesh(numbers), value
    if isinstance(value, dict) and value.get('side') in ('A', 'B') and _donor(value.get('look')):
        return value['look']['mesh'], value['side']
    return own_mesh(numbers), X


def side_least(mesh):
    """The least distance between a wall's faces at which each side of the catalogued look of `mesh` builds
    ({A, B}, looks.side_facts), or None where the catalogue does not hold it."""
    import looks
    try:
        e = looks.entry('wall', mesh)
    except (OSError, ValueError, KeyError):
        return None
    facts = looks.side_facts(e['recipe']) if e and e.get('recipe') else None
    return facts['least'] if facts else None


def applied(generated, choices, least=side_least):
    """The made wall's request `generated` (the free form) with the look's `choices` (the module's notes): its numbers'
    LEFT fields its own, every other field the look's; the request's other fields its own. Gives (generated, notes:
    [(code, words)]): what does not fit is said and given as near as it can be, never refused:

    - a face showing a side of another look the wall is too thin for (wall_faces.js faceNeeds: the two sides' least
      distances halved and added, `least(mesh)` giving each look's, the catalogue's) shows its own side instead, its
      zones kept (look-face-thin);
    - zones of a form the record's rule does not read here (made_materials.problem) are left out (look-zones).

    LookError where the request is not a made wall's in the free form (look-form: the editor writes it anew once it
    is edited)."""
    target = _numbers(generated)
    if not is_free(generated):
        raise LookError('look-form', 'the wall is of an older form, without free numbers: change its size once in the '
                                     'editor (the page writes it anew in the free form), then give it the look')
    if not isinstance(choices, dict):
        raise LookError('look-choices', 'a look\'s choices are a record of a wall\'s numbers')
    numbers = {k: copy.deepcopy(v) for k, v in target.items() if k in LEFT}
    numbers.update({k: copy.deepcopy(v) for k, v in choices.items() if k not in LEFT})
    notes = []
    thick = numbers['y1'] - numbers['y0'] if all(isinstance(numbers.get(k), (int, float)) for k in ('y0', 'y1')) else None
    if least is not None and thick is not None and isinstance(numbers.get('sides'), dict):
        for X in ('A', 'B'):
            mesh, side = face_of(numbers, X)
            if mesh == own_mesh(numbers):
                continue
            other_mesh, other_side = face_of(numbers, 'B' if X == 'A' else 'A')
            mine, theirs = least(mesh), least(other_mesh)
            if not mine or not theirs:
                continue
            need = (theirs.get(other_side, 0) + mine.get(side, 0)) / 2
            if need > thick + THIN:
                value = numbers['sides'].get(X)
                zones = made_materials.face_zones(value)
                numbers['sides'] = dict(numbers['sides'])
                if zones:
                    numbers['sides'][X] = dict(zones)
                else:
                    numbers['sides'].pop(X)
                if not numbers['sides']:
                    numbers.pop('sides')
                notes.append(('look-face-thin', 'face %d shows side %s of %s, which needs the wall %s thick (it is %s): it '
                              'shows side %s of the wall\'s own look' % (1 if X == 'A' else 2, side, short(mesh),
                                                                       _units(need), _units(thick), X)))
    out = dict(generated, wall=numbers)
    problem = made_materials.problem(out)
    if problem:
        numbers.pop('materials', None)
        if isinstance(numbers.get('sides'), dict):
            sides = made_materials.bases(numbers['sides'])
            if sides:
                numbers['sides'] = sides
            else:
                numbers.pop('sides')
        notes.append(('look-zones', 'its materials are left out: %s' % problem[1]))
        out = dict(generated, wall=numbers)
    return out, notes


def _units(v):
    return ('%.1f' % v).rstrip('0').rstrip('.')


def short(path):
    return str(path).split('.')[-1]


def references(choices):
    """The materials the look names: [(zone, material)], in made_materials' ZONE_ORDER ({game: path} or {asset,
    revision})."""
    probe = dict(kind=KIND, version=FREE_VERSION, wall=dict(choices or {}, free=1))
    return [(zone, copy.deepcopy(entry['material'])) for zone, entry in made_materials.named(probe)
            if isinstance(entry, dict) and isinstance(entry.get('material'), dict)]


def assets_of(choices):
    """{material id: [revisions]} of the materials from pictures the look names."""
    out = {}
    for _, m in references(choices):
        if 'asset' in m:
            out.setdefault(m['asset'], set()).add(m.get('revision'))
    return {k: sorted(v) for k, v in sorted(out.items())}


def base_of(choices):
    """The base look the choices name: dict(mesh, name, setting, catalogued, plain, id)."""
    import looks
    choices = choices or {}
    look = choices.get('look')
    mesh = _donor(look)['mesh'] if _donor(look) else DEFAULT_MESH
    try:
        e = looks.entry('wall', mesh)
    except (OSError, ValueError, KeyError):
        e = None
    name = (e or {}).get('name') or ('Bar inside wall' if mesh == DEFAULT_MESH else short(mesh))
    return dict(mesh=mesh, id=look if isinstance(look, str) else None, name=name, setting=(e or {}).get('setting'),
                catalogued=e is not None, plain=choices.get('plain') is True)


def _material_words(m, names):
    if 'game' in m:
        return short(m['game'])
    name = (names or {}).get(m.get('asset'))
    return '%s (yours)' % name if name else '%s (from pictures, not in your library)' % m.get('asset')


ZONE_WORDS = {'surface': 'its surface', 'band': 'its band', 'trims': 'its trims'}


def words(choices, names=None, looks_named=None):
    """What a look keeps and leaves, in lines (the Save as look window's, `mapmaker asset show --type look`'s):
    {keeps: [line], leaves: [line]}. `names` {material id: name} the library's; `looks_named(mesh)` a look's name."""
    choices = choices or {}
    base = base_of(choices)

    def look_name(mesh):
        if looks_named:
            got = looks_named(mesh)
            if got:
                return got
        return base['name'] if mesh == base['mesh'] else base_of(dict(look=dict(mesh=mesh, measure=1)))['name']
    keeps = []
    if base['plain']:
        keeps.append('No look chosen: a wall given it is drawn plain, the Build making it in the default look')
    numbers = dict(choices, free=1)
    sides = choices.get('sides') if isinstance(choices.get('sides'), dict) else {}
    for X in ('A', 'B'):
        mesh, side = face_of(numbers, X)
        parts = ['%s, side %s' % (look_name(mesh), side)]
        for zone, entry in sorted(made_materials.face_zones(sides.get(X)).items()):
            if isinstance(entry, dict) and isinstance(entry.get('material'), dict):
                parts.append('%s %s%s' % (ZONE_WORDS.get(zone, 'its ' + zone), _material_words(entry['material'], names),
                                          ', mapped' if entry.get('mapping') else ''))
        value = sides.get(X)
        if made_materials.is_entry(value):
            parts += ['its %s' % k for k in sorted(value) if k not in made_materials.FACE_KEYS]
        keeps.append('Face %d: %s' % (1 if X == 'A' else 2, '; '.join(parts)))
    materials = choices.get('materials') if isinstance(choices.get('materials'), dict) else {}
    trim = materials.get('trim')
    keeps.append('Trims: %s' % (_material_words(trim['material'], names) if isinstance(trim, dict) and isinstance(
        trim.get('material'), dict) else 'as its faces\' looks have them'))
    inside = materials.get('inside')
    body = ['inside %s' % (_material_words(inside['material'], names) if isinstance(inside, dict) and isinstance(
        inside.get('material'), dict) else 'as the look\'s')]
    if 'fragments' in choices:
        body.append('fragments %s' % (choices['fragments'] if isinstance(choices['fragments'], str) else 'as set'))
    keeps.append('Body: %s (the faces a break shows, as face 1\'s look)' % ', '.join(body))
    for zone in sorted(set(materials) - {'trim', 'inside'}):
        entry = materials[zone]
        if isinstance(entry, dict) and isinstance(entry.get('material'), dict):
            keeps.append('The %s: %s' % (zone, _material_words(entry['material'], names)))
    surfaces = ((choices.get('mapping') or {}).get('surfaces') or {}) if isinstance(choices.get('mapping'), dict) else {}
    faces = surfaces.get('faces')
    keeps.append('Mapping: %s' % (_mapping_words(faces) if isinstance(faces, dict) else 'the faces as their looks have them'))
    known = {'look', 'plain', 'sides', 'materials', 'mapping', 'fragments'}
    extra = sorted(k for k in choices if k not in known and k not in LEFT)
    if extra:
        keeps.append('Also: %s' % ', '.join(extra))
    return dict(keeps=keeps, leaves=list(LEAVES))


def _mapping_words(s):
    mode = s.get('mode')
    if mode == 'size':
        return 'the faces repeat every %s by %s units%s' % (_units(s.get('u', 0)), _units(s.get('v', 0)),
                                                               ', aligned to the world' if s.get('world') else '')
    if mode == 'fit':
        return 'the faces fit %s by %s times' % (_units(s.get('u', 0)), _units(s.get('v', 0)))
    return 'the faces %s %s by %s' % (mode, _units(s.get('u', 0)), _units(s.get('v', 0)))


# ---------------------------------------------------------------- the record's rule

def _bad(message):
    from projects import ProjectError
    return ProjectError(422, 'This asset can\'t be used: ' + message)


def _text(value, most, what):
    if not isinstance(value, str) or not value.strip() or len(value) > most or any(ord(c) < 32 for c in value):
        raise _bad('%s is not a text of 1 to %d characters.' % (what, most))


def check_choices(choices):
    """A look's choices (the module's notes), held to the rules a made wall's numbers are: a ProjectError 422 naming
    what is wrong. A field of the wall's numbers this editor does not know is kept as data (a later stage's)."""
    if not isinstance(choices, dict):
        raise _bad('its choices are not a record of a wall\'s numbers.')
    # A look saved before cap was in LEFT can contain it. Keep the original record and digest
    # readable. applied() ignores that field on the look, and choices_of() never writes it.
    left = sorted(k for k in choices if k in LEFT and k != 'cap')
    if left:
        raise _bad('it keeps %s, which a look leaves to each wall (%s).' % (', '.join(left), LEFT[left[0]]))
    look = choices.get('look')
    if look is not None and not (isinstance(look, str) and look in LOOK_IDS):
        import looks
        try:
            looks.check_look('wall', look)
        except looks.LookError as error:
            raise _bad('its base look is none: %s.' % error) from None
    if 'plain' in choices and not isinstance(choices['plain'], bool):
        raise _bad('its plain is not true or false.')
    if 'mapping' in choices:
        try:
            uv_mapping.check(choices['mapping'])
        except uv_mapping.MappingError as error:
            raise _bad('its mapping: %s.' % error) from None
    sides = choices.get('sides')
    if sides is not None:
        if not isinstance(sides, dict) or set(sides) - {'A', 'B'}:
            raise _bad('its sides are not {A, B}: what each face shows.')
        for X, value in sides.items():
            base = made_materials.face_base(value, X)
            if base in ('A', 'B'):
                continue
            if not (isinstance(base, dict) and set(base) == {'look', 'side'} and base['side'] in ('A', 'B')):
                raise _bad('its face %s shows neither a side of its look nor {look, side} of another.' % X)
            import looks
            try:
                looks.check_look('wall', base['look'])
            except looks.LookError as error:
                raise _bad('its face %s shows no look: %s.' % (X, error)) from None
    problem = made_materials.problem(dict(kind=KIND, version=FREE_VERSION, wall=dict(choices, free=1)))
    if problem:
        raise _bad('its materials: %s.' % problem[1])


def check(document):
    """The record of a saved look (asset_store's validator: its common fields are the store's): its piece, its
    setting and its choices."""
    if document.get('piece') not in PIECES:
        raise _bad('its piece is none of %s.' % ', '.join(PIECES))
    if document.get('setting') is not None:
        _text(document['setting'], 40, 'its setting')
    check_choices(document.get('choices'))


__all__ = ['DEFAULT_MESH', 'LEAVES', 'LEFT', 'LookError', 'OWN', 'PIECES', 'applied', 'assets_of', 'base_of', 'check',
           'check_choices', 'choices_of', 'face_of', 'is_free', 'own_mesh', 'references', 'side_least', 'words']
