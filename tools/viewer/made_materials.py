"""Game materials named on a made piece's zones (the asset library plan, 11.1 as sections 35, 39 and 41 correct it;
stage M2's second half): the record's rule, which the compiler, the prefabs' check, the map maker and the page
(web/made_materials.js) all ask, on tests/made_material_cases.json.

A made piece of the free form (numbers with `free: 1`, its kind's free version) may name one of the game's materials for
each of its zones, a zone being what its look draws in one or more of its slots:

    a wall      each face in its `sides` entry, {base?, trims?, surface?, band?, trim?}:
                  base     what the face shows, a value `sides` held before (a letter, a side of the wall's own look, or
                           {look, side}, a side of another look); left out, the face's own side
                  trims    what the face's trims are, apart from what it shows (stage M3b, the plan's 12.2): 'none' (one
                           flat surface from foot to top in its surface's materials: wall_profile.flat_side), a letter
                           (a side of the wall's own look) or {look, side} (a side of another look); left out, those of
                           what it shows. Not a zone: the shape reads it (stripped gives it as the numbers' `trims`)
                  surface  the face's surface: every slot its look draws the face in (a look that splits its face at a
                           storey draws it in two or three: a band at its foot and the rest above), so naming the surface
                           alone takes the band too
                  band     the band at the face's foot alone (the first of the face's slots), when the face has one
                  trim     the face's trims alone (the slots its trims are drawn in and no face draws in: where the
                           other face's trims and the caps are drawn in the same slot they show it too, which the
                           compiler notes)
                `materials.trim`: every trim and cap slot no face draws in, both faces' and the caps, after any face's
                own `trim` (a face naming its own takes its slots first: the wall's crown is each face's Trims, the
                plan's section 40, answer 2; an older record's one trim reads as before),
                and `materials.inside`: the faces a break shows inside it (the look's interior slot), which the Build
                lights as the game's walls are lit there: by the sun and the lights that fall on them through the
                wall, dark where none does (F-830)
    a floor or roof   `materials.top` (its top, with its edges: the looks draw them in one slot) and `materials.underside`
    a ground shape    `materials.top` (its top, with its sides: one slot)

A zone is {material: {game: "Package.Group.Name"} or {asset: "<id>", revision: n}, mapping?: surface}: a game
material by its path (asset_refs.py's game form) or a material made from the user's pictures (the plan's section 8,
stage L4a: tools/viewer/material_assets.py), and the texture mapping of that zone alone (uv_mapping.py's surface:
{mode, modeV?, u, v, turn?, flipU?, flipV?, offsetU?, offsetV?, world?}), which a trim does not take (its strips keep
their own). A zone the editor does not offer yet is left to its look's material with the reason (a slab's `inside`:
the game's floors and roofs have no inside faces of their own, F-830; `caps`, `ends`, a slab's `edges`, a ground
shape's `sides`: they draw in another zone's slots, which the reason names).

A face entry grew into the plan's 12.2 form ({base, trims, surface}) without a second migration (stage M3b). A face left
as a letter or {look, side} names nothing, as before.

  problem(generated)        None, or (code, words): the zones' shape, as a record must have it to be read (the compiler
                            leaves a piece of a malformed one out, as a malformed mapping)
  left(generated)           [(zone, code, words)]: zones of a well-formed record the rule itself leaves to the look
                            (a zone not offered yet); a material from pictures is named like a game one, and only a
                            use its base can't serve is left, by the compiler (tools/editor/custom_zones.py)
  named(generated)          [(zone, entry)] of every zone named, in ZONE_ORDER: 'A.surface', 'A.band', 'A.trim',
                            'B.surface', 'B.band', 'B.trim', 'trim', 'top', 'underside', then the reserved ones
  face_base(value, X), bases(sides), face_zones(value)   what a face shows, the sides as the geometry reads them, a
                            face's zones
  trims_of(sides), set_trims(generated, X, value)   each face's trims as the geometry reads them, and a face's set
  path_of(entry)            a zone's game path, or None
  asset_of(entry)           a zone's material from pictures ({asset, revision}), or None
  document_assets(document) the materials from pictures a document's zones name, {id: [revisions]}
"""
import copy
from pathlib import Path
import sys

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
paths.use('bake')
import asset_refs  # noqa: E402
import uv_mapping  # noqa: E402  (a zone's mapping is the Build's surface: its one check)

KINDS = {'fracWall': 'wall', 'fracSlab': 'slab', 'ground': 'ground'}
FREE_VERSION = {'fracWall': 5, 'fracSlab': 4, 'ground': 5}      # made_edits.FREE_VERSION, made_free.js's
ZONES = {'fracWall': ('trim', 'inside'), 'fracSlab': ('top', 'underside'), 'ground': ('top',)}
FACE_ZONES = ('surface', 'band', 'trim')
FACE_KEYS = ('base', 'trims') + FACE_ZONES
NO_TRIMS = 'none'               # (wall_profile.NO_TRIMS)
# zones a record may hold that this editor does not offer yet: left to the look's material with the reason
LATER = {'fracWall': ('caps', 'ends'), 'fracSlab': ('edges', 'inside'), 'ground': ('sides',)}
LATER_WORDS = {
    'inside': "what a break shows inside a floor or roof is not offered yet: the game's floors and roofs read have no "
              "faces of their own for it (F-830), so it keeps the look's own material",
    'caps': "a wall's top and bottom have no slot of their own: they draw in its trims' slot, so name its top and "
            "trims (`trim`) or a face's trims",
    'ends': "a wall's ends draw as its faces do: they take its faces' materials",
    'edges': "a floor's or roof's edges draw in its top's slot: name the top",
    'sides': "a ground shape's sides draw in its top's slot: name the top",
}
ZONE_ORDER = ('A.surface', 'A.band', 'A.trim', 'B.surface', 'B.band', 'B.trim', 'trim', 'top', 'underside', 'inside',
              'caps', 'ends', 'edges', 'sides')
# the mapping role a zone's own mapping is read as (uv_mapping.ROLES); a trim takes none
MAPPING_ROLE = {'surface': 'faces', 'band': 'faces', 'top': 'top', 'underside': 'underside'}


def _record(value):
    return isinstance(value, dict)


def is_entry(value):
    """Whether a face's value in `sides` is the entry form ({base?, trims?, surface?, band?, trim?}), not a letter or
    {look, side}."""
    return _record(value) and 'look' not in value and 'side' not in value


def face_base(value, X):
    """What face X shows: its value's base (the value itself for a letter or {look, side}; an entry's `base`, its own
    side X where it gives none)."""
    if is_entry(value):
        return value.get('base', X)
    return value


def face_zones(value):
    """A face's named zones, {surface?, band?, trim?} ({} for a letter or {look, side})."""
    return {k: value[k] for k in FACE_ZONES if k in value} if is_entry(value) else {}


def trims_of(sides):
    """A wall's `sides` entries' trims as its shape reads them ({face: 'none', a letter or {look, side}}: the numbers'
    `trims`, wall_profile.face_trims), the faces that name none left out; None where none does."""
    if not _record(sides):
        return None
    out = {X: v['trims'] for X, v in sorted(sides.items()) if is_entry(v) and 'trims' in v}
    return out or None


def bases(sides):
    """A wall's `sides` as its shape reads them (wall_profile.shown_sides' values): each face's base, the faces
    showing their own side left out; None where none is left."""
    if not _record(sides):
        return sides
    out = {}
    for X, value in sides.items():
        base = face_base(value, X)
        if base != X:
            out[X] = base
    return out or None


def path_of(entry):
    """A zone's game material path, or None (a material from pictures, a malformed zone)."""
    m = entry.get('material') if _record(entry) else None
    return m.get('game') if _record(m) and isinstance(m.get('game'), str) else None


def asset_of(entry):
    """A zone's material from pictures, {asset, revision}, or None (a game material, a malformed zone)."""
    m = entry.get('material') if _record(entry) else None
    if _record(m) and 'asset' in m and not asset_refs.reference_problem(m, 'material'):
        return dict(asset=m['asset'], revision=m['revision'])
    return None


def _numbers(g):
    if not _record(g) or g.get('kind') not in KINDS:
        return None
    n = g.get(KINDS[g['kind']])
    return n if _record(n) else None


def _base_problem(value, X, field='base'):
    if value in ('A', 'B') or (field == 'trims' and value == NO_TRIMS):
        return None
    look = value.get('look') if _record(value) else None
    if (_record(value) and set(value) == {'look', 'side'} and value['side'] in ('A', 'B') and _record(look)
            and isinstance(look.get('mesh'), str) and '.' in look['mesh'] and isinstance(look.get('measure'), int)
            and not isinstance(look.get('measure'), bool) and look['measure'] >= 1 and set(look) <= {'mesh', 'measure'}):
        return None
    if field == 'trims':
        return ('face-trims', "face %s's trims are 'none', 'A' or 'B', a side of the wall's own look, or {look: {mesh, "
                              "measure}, side}, a side of another" % X)
    return ('face-base', "face %s's base is what it shows: 'A' or 'B', a side of the wall's own look, or {look: {mesh, "
                         "measure}, side}, a side of another" % X)


def zone_problem(entry, zone, kind):
    """Whether a zone's entry has the form the module says: None, or (code, words). `zone` its key ('surface', 'band',
    'trim', 'top', 'underside', or a reserved one), `kind` the request's."""
    if not _record(entry) or set(entry) - {'material', 'mapping'} or 'material' not in entry:
        return ('zone', 'a zone is {material: {"game": "Package.Group.Name"}, mapping?} (the %s has %r)' % (zone, entry))
    problem = asset_refs.reference_problem(entry['material'], 'material')
    if problem:
        return (problem[0], 'the %s: %s' % (zone, problem[1]))
    if 'mapping' in entry:
        role = MAPPING_ROLE.get(zone)
        if kind == 'ground' and zone == 'top':
            role = 'top'
        if role is None:
            return ('zone-mapping', "the %s takes no mapping of its own: %s" % (
                zone, "a trim's strips keep their own" if zone == 'trim' else "the faces a break shows take its material's own repeat"
                if zone == 'inside' else 'it is not offered yet'))
        try:
            uv_mapping.check({'surfaces': {role: entry['mapping']}})
        except uv_mapping.MappingError as error:
            return ('zone-mapping', 'the %s\'s mapping: %s' % (zone, error))
    return None


def problem(generated):
    """Whether a made piece's request names its zones' materials in the module's form: None (it names none, or names
    them so), or (code, words)."""
    n = _numbers(generated)
    if n is None:
        return None
    kind = generated['kind']
    if kind == 'fracWall' and 'trims' in n:
        return ('trims-field', "a face's trims go in its sides entry ({A: {trims}}), not in the wall's numbers")
    sides = n.get('sides') if kind == 'fracWall' else None
    entries = [(X, v) for X, v in sides.items() if is_entry(v)] if _record(sides) else []
    for X, v in sides.items() if _record(sides) else ():
        if _record(v) and not is_entry(v) and set(v) - {'look', 'side'}:
            return ('face-entry', "face %s shows {look, side}, or its entry {base?, trims?, surface?, band?, trim?} "
                                  "names what it shows as its base (it has %s)" % (X, ', '.join(sorted(map(str, v)))))
    if 'materials' not in n and not entries:
        return None
    if generated.get('version') != FREE_VERSION[kind] or n.get('free') != 1:
        return ('zones-free', "materials are named on a made piece of the free form (numbers with free 1, version %d): "
                              "its numbers are an older form, which the editor writes anew when it is edited"
                % FREE_VERSION[kind])
    if 'materials' in n:
        m = n['materials']
        known = ZONES[kind] + LATER[kind]
        if not _record(m) or not m:
            return ('materials', "a made piece's materials are {zone: {material}}, its zones %s" % ', '.join(ZONES[kind]))
        extra = sorted(str(k) for k in m if k not in known)
        if extra:
            return ('zone-unknown', 'a %s has no zone %s (its zones: %s%s)' % (
                KINDS[kind], ', '.join(extra), ', '.join(ZONES[kind]),
                '; a face names its surface and band in its sides entry' if kind == 'fracWall' else ''))
        for zone in sorted(m):
            p = zone_problem(m[zone], zone, kind)
            if p:
                return p
    for X, v in entries:
        extra = sorted(str(k) for k in v if k not in FACE_KEYS)
        if extra or not any(k in v for k in FACE_ZONES + ('trims',)):
            return ('face-entry', "face %s's entry is {base?, trims?, surface?, band?, trim?} with its trims or a zone "
                    "(it has %s)" % (X, ', '.join(sorted(map(str, v))) or 'nothing'))
        for field in ('base', 'trims'):
            if field in v:
                p = _base_problem(v[field], X, field)
                if p:
                    return p
        for zone in FACE_ZONES:
            if zone in v:
                p = zone_problem(v[zone], zone, kind)
                if p:
                    return ('%s' % p[0], 'face %s: %s' % (X, p[1]))
    return None


def named(generated):
    """[(zone, entry)] of every zone the request names (problem's form assumed), in ZONE_ORDER."""
    n = _numbers(generated)
    if n is None:
        return []
    out = {}
    if generated['kind'] == 'fracWall' and _record(n.get('sides')):
        for X in 'AB':
            for zone, entry in face_zones(n['sides'].get(X)).items():
                out['%s.%s' % (X, zone)] = entry
    for zone, entry in (n.get('materials') or {}).items() if _record(n.get('materials')) else ():
        out[zone] = entry
    return [(z, out[z]) for z in ZONE_ORDER if z in out]


def left(generated):
    """[(zone, code, words)] of the zones of a well-formed request that the rule itself leaves to the look's own
    material: a zone not offered yet (LATER)."""
    out = []
    kind = (generated or {}).get('kind')
    for zone, entry in named(generated):
        base = zone.split('.')[-1]
        if kind in LATER and base in LATER[kind]:
            out.append((zone, 'zone-not-offered', LATER_WORDS[base]))
    return out


def _records(document):
    records = (document or {}).get('added') if isinstance((document or {}).get('added'), list) else (document or {}).get('pieces')
    return records if isinstance(records, list) else []


def paint_sources(record):
    """Live material references in a placement's editable palette, including dormant layers.
    Callers changing a reference work on a deep copy of the document."""
    paint = record.get('surfacePaint') if _record(record) else None
    surfaces = paint.get('surfaces') if _record(paint) else None
    for s in surfaces if isinstance(surfaces, list) else ():
        palette = s.get('palette') if _record(s) else None
        ref = palette.get('material') if _record(palette) else None
        if _record(ref) and 'asset' in ref and not asset_refs.reference_problem(ref, 'material'):
            yield ref
        layers = palette.get('layers') if _record(palette) else None
        for layer in layers if isinstance(layers, list) else ():
            ref = layer.get('source') if _record(layer) else None
            if _record(ref) and 'asset' in ref and not asset_refs.reference_problem(ref, 'material'):
                yield ref


def document_assets(document):
    """{material id: sorted revisions} of the materials from pictures a project's added records (or a prefab's pieces)
    name on their zones or in their paint layers."""
    out = {}
    for rec in _records(document):
        for ref in paint_sources(rec):
            out.setdefault(ref['asset'], set()).add(ref['revision'])
        g = rec.get('generated') if _record(rec) else None
        if not _record(g) or g.get('kind') not in KINDS or problem(g):
            continue
        for _, entry in named(g):
            ref = asset_of(entry)
            if ref:
                out.setdefault(ref['asset'], set()).add(ref['revision'])
    return {k: sorted(v) for k, v in sorted(out.items())}


def document_paths(document):
    """The game material paths a project's added records (or a prefab's pieces) name on their zones, each once, in
    their order."""
    out = []
    records = (document or {}).get('added') if isinstance((document or {}).get('added'), list) else (document or {}).get('pieces')
    for rec in records if isinstance(records, list) else ():
        g = rec.get('generated') if _record(rec) else None
        if not _record(g) or g.get('kind') not in KINDS or problem(g):
            continue
        for _, entry in named(g):
            path = path_of(entry)
            if path and path not in out:
                out.append(path)
    return out


def stripped(generated):
    """The request as its shape reads it: a wall's sides as their bases (bases), each face's trims as the numbers'
    `trims` (trims_of) and no `materials`; the request itself where it names none."""
    n = _numbers(generated)
    if n is None or not (named(generated) or (generated['kind'] == 'fracWall' and trims_of(n.get('sides')))):
        return generated
    key = KINDS[generated['kind']]
    out = {k: v for k, v in n.items() if k not in ('materials', 'trims')}
    if 'sides' in out:
        sides = bases(out['sides'])
        trims = trims_of(out['sides'])
        if sides:
            out['sides'] = sides
        else:
            del out['sides']
        if trims:
            out['trims'] = trims
    return dict(generated, **{key: out})


class ZoneError(ValueError):
    """A zone that can't be set: its `code` and words (set_zone)."""

    def __init__(self, code, words):
        super().__init__(words)
        self.code = code


def game_zone(path, mapping=None):
    """A zone naming the game material `path` ('Package.Group.Name'), mapped by `mapping` (a surface of uv_mapping's
    form) where given."""
    return dict(material=dict(game=path), **({'mapping': copy.deepcopy(mapping)} if mapping else {}))


def asset_zone(asset, revision, mapping=None):
    """A zone naming the material from pictures `asset` at `revision`, mapped by `mapping` where given."""
    return dict(material=dict(asset=asset, revision=int(revision)), **({'mapping': copy.deepcopy(mapping)} if mapping else {}))


def zone_keys(kind):
    """Every zone key a request of `kind` may name, the ones offered first."""
    faces = ['%s.%s' % (X, z) for X in 'AB' for z in FACE_ZONES] if kind == 'fracWall' else []
    return faces + list(ZONES.get(kind, ())) + list(LATER.get(kind, ()))


def set_zone(generated, zone, entry):
    """A copy of the request with `zone` naming `entry` (a zone, game_zone's form) or, for None, naming nothing: a
    wall's face zone ('A.surface', 'B.band') in that face's sides entry (the face's base kept as it was; a face left
    naming nothing goes back to its base, or out), every other in `materials` (out when it names nothing). ZoneError
    where the request is not a made piece of the free form, has no such zone, or would not be one the rule reads."""
    n = _numbers(generated)
    kind = (generated or {}).get('kind') if _record(generated) else None
    if n is None:
        raise ZoneError('kind', 'materials are named on a made wall, floor, roof or ground shape')
    if generated.get('version') != FREE_VERSION[kind] or n.get('free') != 1:
        raise ZoneError('zones-free', problem(dict(generated, **{KINDS[kind]: dict(n, materials={'x': {}})}))[1])
    if zone not in zone_keys(kind):
        raise ZoneError('zone-unknown', 'a %s has no zone %s (its zones: %s)' % (KINDS[kind], zone, ', '.join(zone_keys(kind))))
    out = copy.deepcopy(n)
    if '.' in zone:
        X, part = zone.split('.')
        sides = dict(out.get('sides') or {}) if _record(out.get('sides')) else {}
        value = sides.get(X)
        e = dict(value) if is_entry(value) else ({} if value is None else {'base': value})
        if entry is None:
            e.pop(part, None)
        else:
            e[part] = copy.deepcopy(entry)
        if any(k in e for k in FACE_ZONES + ('trims',)):
            sides[X] = e
        elif 'base' in e:
            sides[X] = e['base']
        else:
            sides.pop(X, None)
        if sides:
            out['sides'] = sides
        else:
            out.pop('sides', None)
    else:
        m = dict(out.get('materials') or {}) if _record(out.get('materials')) else {}
        if entry is None:
            m.pop(zone, None)
        else:
            m[zone] = copy.deepcopy(entry)
        if m:
            out['materials'] = m
        else:
            out.pop('materials', None)
    g = dict(generated, **{KINDS[kind]: out})
    p = problem(g)
    if p:
        raise ZoneError(*p)
    return g


def zone_of(generated, zone):
    """The entry the request names on `zone`, or None."""
    return dict(named(generated)).get(zone)


def set_trims(generated, X, value):
    """A copy of the wall's request with face X's trims set to `value` ('none', a letter or {look: {mesh, measure},
    side}; None: those of what the face shows, the field taken out), the face's base and zones kept; a face left naming
    nothing goes back to its base, or out. ZoneError where the request is not a made wall of the free form or the value
    is not one the rule reads."""
    n = _numbers(generated)
    if n is None or generated.get('kind') != 'fracWall':
        raise ZoneError('kind', "a face's trims are a made wall's")
    if generated.get('version') != FREE_VERSION['fracWall'] or n.get('free') != 1:
        raise ZoneError('zones-free', problem(dict(generated, wall=dict(n, materials={'x': {}})))[1])
    if X not in ('A', 'B'):
        raise ZoneError('face', "a wall's faces are A and B (it has %r)" % (X,))
    out = copy.deepcopy(n)
    sides = dict(out.get('sides') or {}) if _record(out.get('sides')) else {}
    v = sides.get(X)
    e = dict(v) if is_entry(v) else ({} if v is None else {'base': v})
    if value is None:
        e.pop('trims', None)
    else:
        e['trims'] = copy.deepcopy(value)
    if any(k in e for k in FACE_ZONES + ('trims',)):
        sides[X] = e
    elif 'base' in e:
        sides[X] = e['base']
    else:
        sides.pop(X, None)
    if sides:
        out['sides'] = sides
    else:
        out.pop('sides', None)
    g = dict(generated, wall=out)
    p = problem(g)
    if p:
        raise ZoneError(*p)
    return g


__all__ = ['KINDS', 'FREE_VERSION', 'ZONES', 'FACE_ZONES', 'NO_TRIMS', 'LATER', 'ZONE_ORDER', 'MAPPING_ROLE', 'ZoneError',
           'is_entry', 'face_base', 'face_zones', 'trims_of', 'bases', 'path_of', 'asset_of', 'zone_problem', 'problem',
           'named', 'left', 'document_paths', 'document_assets', 'paint_sources', 'stripped', 'game_zone', 'asset_zone', 'zone_keys',
           'set_zone', 'zone_of', 'set_trims']
