"""A material made from the user's own pictures, as the asset store keeps it (the asset library plan, 4.2, 8.1 and 8.2;
stage L4a): its record's rule, which asset_store.py's check asks (`validate`), its pictures held to the one reader
(tools/bake/picture_file.py: `check_picture`), a new record made from pictures (`made`) and a record changed
(`changed`), for the map maker, the page's routes and a bundle alike. The store itself (asset_store.AssetStore) is the
one writer; what the Build makes of a material is tools/bake/material_pictures.py's.

The record, `xcom-map-workshop/material` schema 1, beside asset_store's common fields and `files` (each picture's role
`picture`, its name `<role>.<kind>`, its kind told by its bytes):

  pictures   {role: file}: `colour` (required), `normal`, and either `mask` (a packed mask as the game's own: red the
             shine, green the glow, blue the metal) or any of `shine`, `metal`, `glow` (grey pictures)
  normal     {green: directx | opengl, by: given | name | default}, with a normal picture alone: a DirectX one keeps its
             green, an OpenGL one has it turned once; `by` says what chose it (an agent's or the user's word, the file
             name, picture_file.green_guess, or the default, DirectX, the game's own)
  repeat     [along, up]: game units a repeat (1 to 100,000), [192, 192] by default (two tiles)
  mapping    `tile` (repeats both ways) or `along` (repeats along only and is fitted once across, a band such as a
             dado: its foot at the zone's foot): the default mapping a zone takes when it names the material, which
             the zone's own mapping overrides
  surface    one of material_pictures.SURFACES' (stone, brick, plaster, concrete, tile, sand, dirt, earth, gravel,
             metal, wood, glass, cloth, asphalt, foliage, water, alien): its physical material in the game
  sizes      {colour?, normal?, mask?: [w, h]}: the output size of each, a power of two a side from 64, the longer at
             most 1,024 (512 for the mask) and the picture's own; left out, picture_file.fit_size's
  values     {shine?: 0 to 1, glow?: 0 to 16, tint?: [r, g, b] 0 to 1}: the shine where no picture gives it (0.2), the
             glow strength where it glows (1), a tint multiplied into the colour in linear light
  roughness  true, with a shine picture alone (left out otherwise): the shine picture is a roughness picture, read
             turned over (the game's shine is one less the roughness; stage L4b, the page's reading of a `_roughness`)

A material is made for no one use: it carries no base. The Build writes an instance on the base each use needs
(material_pictures.uses), and `mapmaker asset show` says which uses work.

    validate(document)            the record checked (a ProjectError of asset_store.bad's form)
    check_picture(name, data)     a picture file held to its name's kind and the reader's limits (picture_file.header)
    made(pictures, **fields)      (record fields, files, notes) of a new material: `pictures` {role: (bytes, given name)}
    changed(record, files, pictures=None, **fields)   (record fields, files given anew, notes) of a change
    facts(record, files)          what asset show and the page say of it: each picture's size as read and as built,
                                  its uses, its weight at its sizes and each smaller size's
    users(store, aid, documents)  what names it: the store's models whose slots are bound to it, the documents whose
                                  zones name it (a delete names them, and goes ahead)
"""
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py (review finding 54)
import paths  # noqa: E402
paths.use('bake')
import material_pictures  # noqa: E402
import picture_file  # noqa: E402

ROLES = ('colour', 'normal', 'mask', 'shine', 'metal', 'glow')
GREYS = ('shine', 'metal', 'glow')
GREENS = ('directx', 'opengl')
GREEN_BY = ('given', 'name', 'default')
SIZE_LIMITS = dict(colour=1024, normal=1024, mask=512)
REPEAT_RANGE = (1.0, 1e5)
VALUES = dict(shine=(0.0, 1.0), glow=(0.0, 16.0))
FIELDS = ('files', 'pictures', 'normal', 'repeat', 'mapping', 'surface', 'sizes', 'values', 'roughness')


def _store():
    import asset_store
    return asset_store


def _power(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= picture_file.MIN_SIDE and v & (v - 1) == 0


def validate(document):
    """The material's record checked whole (the module's notes)."""
    s = _store()
    bad = s.bad
    s._record(document, s.COMMON + FIELDS, 'it', ('files', 'pictures', 'repeat', 'mapping', 'surface'))
    files = s._files(document, ('picture',))
    pictures = document['pictures']
    if not isinstance(pictures, dict) or 'colour' not in pictures:
        raise bad('its pictures are not a record of its roles with its colour picture ({"colour": "colour.png", ...}).')
    for role, name in pictures.items():
        if role not in ROLES:
            raise bad(f'it has a picture of the role {str(role)[:40]!r}, which is none of {", ".join(ROLES)}.')
        if name not in files:
            raise bad(f'its {role} picture names a file it does not keep.')
        if not str(name).startswith(role + '.'):
            raise bad(f'its {role} picture is kept as {name}, not under its role\'s name.')
    if 'mask' in pictures and any(g in pictures for g in GREYS):
        raise bad('it has a packed mask and grey pictures of shine, metal or glow: give the one or the others.')
    if sorted(files) != sorted(set(pictures.values())):
        raise bad('it keeps a picture no role takes.')
    normal = document.get('normal')
    if 'normal' in pictures:
        s._record(normal, ('green', 'by'), 'its normal', ('green', 'by'))
        if normal['green'] not in GREENS or normal['by'] not in GREEN_BY:
            raise bad('its normal\'s green is not directx or opengl, chosen as given, by name or by default.')
    elif normal is not None:
        raise bad('it says how its normal map\'s green runs, but keeps no normal map.')
    if 'roughness' in document and (document['roughness'] is not True or 'shine' not in pictures):
        raise bad('it says its shine picture is a roughness picture (roughness: true) but keeps no shine picture.')
    repeat = document['repeat']
    if not isinstance(repeat, list) or len(repeat) != 2:
        raise bad('its repeat is not two numbers, along and up.')
    for v in repeat:
        s._number(v, *REPEAT_RANGE, 'its repeat')
    if document['mapping'] not in material_pictures.MAPPINGS:
        raise bad('its mapping is not tile or along.')
    if document['surface'] not in material_pictures.SURFACES:
        raise bad(f'its surface is none of {", ".join(material_pictures.SURFACES)}.')
    sizes = document.get('sizes', {})
    if not isinstance(sizes, dict):
        raise bad('its sizes are not a record of colour, normal and mask.')
    for key, size in sizes.items():
        if key not in SIZE_LIMITS:
            raise bad(f'it has a size for {str(key)[:40]!r}, which is none of colour, normal and mask.')
        if not isinstance(size, list) or len(size) != 2 or not all(_power(v) for v in size) or max(size) > SIZE_LIMITS[key]:
            raise bad(f'its {key} size is not two powers of two from 64, at most {SIZE_LIMITS[key]}.')
    values = document.get('values', {})
    if not isinstance(values, dict):
        raise bad('its values are not a record.')
    for key, value in values.items():
        if key == 'tint':
            if not isinstance(value, list) or len(value) != 3:
                raise bad('its tint is not three numbers.')
            for v in value:
                s._number(v, 0.0, 1.0, 'its tint')
        elif key in VALUES:
            s._number(value, *VALUES[key], f'its {key}')
        else:
            raise bad(f'it has a value {str(key)[:40]!r}, which is none of shine, glow and tint.')


def check_picture(name, data):
    """A material's picture file: its kind told by its bytes the one its name says, read by the one reader to its
    header (picture_file.header: its sides within the limits). A refusal names what to do."""
    s = _store()
    kind = picture_file.kind_of(data)
    if kind is None or not str(name).endswith('.' + kind):
        raise s.bad(f'its picture {name} is not the {str(name).rsplit(".", 1)[-1].upper()} picture its name says.',
                    code='picture-kind')
    try:
        picture_file.header(data)
    except picture_file.PictureError as error:
        raise s.bad(f'its picture {name}: {error}', code=error.code, **error.numbers) from None


def _read(role, data, given):
    """The picture's facts, or a refusal (422 with its code) naming the role and the file as given."""
    s = _store()
    try:
        return picture_file.header(data)
    except picture_file.PictureError as error:
        raise s.ProjectError(422, f'The {role} picture ({given}) can\'t be used: {error}', code=error.code,
                             role=role, **error.numbers) from None


def _green(normal_given, green, name):
    if green:
        if green not in GREENS:
            raise _store().ProjectError(400, 'A normal map\'s green is directx or opengl.', code='normal-green')
        return dict(green=green, by='given'), None
    guessed, why = picture_file.green_guess(name)
    if guessed:
        return dict(green=guessed, by='name'), why
    return dict(green='directx', by='default'), ('nothing says which way its green runs (%s): it is taken as DirectX, '
                                                 'the game\'s own; if its bumps look pressed in, say opengl' % why)


def _sizes(facts, size):
    """{colour, normal, mask: [w, h]} from the pictures' facts ({role: facts}) at most `size` on the longer side."""
    out = {}
    for key, limit in SIZE_LIMITS.items():
        roles = [key] if key != 'mask' else ['mask', 'shine', 'metal', 'glow']
        have = [facts[r] for r in roles if r in facts]
        if not have:
            continue
        biggest = max(have, key=lambda f: f['width'] * f['height'])
        out[key] = picture_file.fit_size(biggest['width'], biggest['height'], min(limit, size or limit))
    return out


def made(pictures, repeat=None, mapping=None, surface=None, green=None, size=None, values=None, roughness=False):
    """(fields, files, notes) of a new material (the module's notes): `pictures` {role: (bytes, the name it was given
    as)}; the rest the record's fields, each its default where not given (repeat 192 by 192, tile, stone, the green as
    its name says or DirectX, sizes from the pictures at most `size`; `roughness`: its shine picture is a roughness
    picture)."""
    s = _store()
    if 'colour' not in pictures:
        raise s.ProjectError(400, 'A material needs its colour picture.', code='material-colour')
    unknown = sorted(set(pictures) - set(ROLES))
    if unknown:
        raise s.ProjectError(400, f'No picture role {unknown[0]}: they are {", ".join(ROLES)}.', code='material-role')
    if 'mask' in pictures and any(g in pictures for g in GREYS):
        raise s.ProjectError(400, 'Give a packed mask or grey pictures of shine, metal and glow, not both.',
                             code='material-mask')
    files, facts, notes = {}, {}, []
    for role, (data, given) in pictures.items():
        f = _read(role, data, given)
        facts[role] = f
        files['%s.%s' % (role, f['kind'])] = bytes(data)
        if role == 'colour' and f['alpha']:
            notes.append(dict(code='material-alpha', words='its colour picture has an alpha, which is not read: a '
                                                           'material from pictures is opaque'))
    fields = dict(pictures={role: '%s.%s' % (role, facts[role]['kind']) for role in pictures},
                  repeat=[float(v) for v in (repeat or (material_pictures.REPEAT, material_pictures.REPEAT))],
                  mapping=mapping or 'tile', surface=surface or material_pictures.SURFACE,
                  sizes=_sizes(facts, size))
    if 'normal' in pictures:
        fields['normal'], why = _green(True, green, pictures['normal'][1])
        if why:
            notes.append(dict(code='normal-green', words=why))
    elif green:
        raise s.ProjectError(400, 'A green is said of a normal map: give one (--normal).', code='normal-green')
    if values:
        fields['values'] = dict(values)
    if roughness:
        if 'shine' not in pictures:
            raise s.ProjectError(400, 'A roughness picture is a shine picture read turned over: give one as shine.',
                                 code='material-roughness')
        fields['roughness'] = True
    return fields, files, notes


def changed(record, files, pictures=None, **fields):
    """(fields, files given anew, notes) of `record` changed (the module's notes): `pictures` {role: (bytes, given name)
    or None to take it away}; `fields` repeat, mapping, surface, green, size, values (a record merged into the record's,
    a value None taken away), roughness (true or false), each where given."""
    s = _store()
    out = {k: v for k, v in record.items() if k not in ('schema', 'schemaVersion', 'id', 'revision', 'savedAt', 'created',
                                                         'files')}
    new_files, notes = {}, []
    facts = {}
    current = dict(out['pictures'])
    for role, given in (pictures or {}).items():
        if role not in ROLES:
            raise s.ProjectError(400, f'No picture role {role}: they are {", ".join(ROLES)}.', code='material-role')
        if given is None:
            if role == 'colour':
                raise s.ProjectError(400, 'A material keeps its colour picture: give another to change it.',
                                     code='material-colour')
            current.pop(role, None)
            continue
        data, name = given
        f = _read(role, data, name)
        facts[role] = f
        stored = '%s.%s' % (role, f['kind'])
        current[role] = stored
        new_files[stored] = bytes(data)
        if role == 'normal' and not fields.get('green'):
            out['normal'], why = _green(True, None, name)
            if why:
                notes.append(dict(code='normal-green', words=why))
        if role in ('mask',) and any(g in current for g in GREYS):
            for g in GREYS:
                current.pop(g, None)
            notes.append(dict(code='material-mask', words='the packed mask takes the place of its grey pictures'))
        if role in GREYS and 'mask' in current:
            current.pop('mask')
            notes.append(dict(code='material-mask', words='its grey pictures take the place of its packed mask'))
    out['pictures'] = current
    if 'normal' not in current:
        out.pop('normal', None)
    if fields.get('roughness') is not None:
        if fields['roughness']:
            out['roughness'] = True
        else:
            out.pop('roughness', None)
    if 'shine' not in current:
        out.pop('roughness', None)
    if fields.get('green'):
        if 'normal' not in current:
            raise s.ProjectError(400, 'It keeps no normal map whose green to set.', code='normal-green')
        out['normal'], _ = _green(True, fields['green'], None)
    for key in ('repeat', 'mapping', 'surface'):
        if fields.get(key) is not None:
            out[key] = [float(v) for v in fields[key]] if key == 'repeat' else fields[key]
    sizes = dict(out.get('sizes') or {})
    for key in list(sizes):
        if key == 'mask' and not any(r in current for r in ('mask',) + GREYS):
            sizes.pop(key)
        elif key != 'mask' and key not in current:
            sizes.pop(key)
    if facts or fields.get('size'):
        whole = {r: picture_file.header(new_files[current[r]] if current[r] in new_files else files[current[r]])
                 for r in current}
        made_sizes = _sizes(whole, fields.get('size'))
        for key, size in made_sizes.items():
            roles = [key] if key != 'mask' else ['mask', 'shine', 'metal', 'glow']
            if fields.get('size') or any(r in facts for r in roles) or key not in sizes:
                sizes[key] = size
    out['sizes'] = sizes
    if fields.get('values') is not None:
        v = dict(out.get('values') or {})
        for key, value in fields['values'].items():
            if value is None:
                v.pop(key, None)
            else:
                v[key] = value
        if v:
            out['values'] = v
        else:
            out.pop('values', None)
    return out, new_files, notes


def users(store, aid, documents=()):
    """[dict(kind, id, name, where)] of what names the material `aid`: the store's models whose slots are bound to it,
    and of `documents` ([(kind 'project' | 'prefab', id, name, document)]) each whose made pieces' zones name it. A
    delete goes ahead and names them (a Build then leaves their zones and slots to the look, saying so)."""
    import made_materials
    out = []
    for row in store.list('model') if store is not None else []:
        if row.get('state') != 'ok':
            continue
        try:
            record = store.load('model', row['id'])
        except _store().ProjectError:
            continue
        slots = [s.get('name') for s in record.get('slots') or []
                 if isinstance(s, dict) and isinstance(s.get('material'), dict) and s['material'].get('asset') == aid]
        if slots:
            out.append(dict(kind='model', id=row['id'], name=record.get('name'),
                            where='its slot%s %s' % ('' if len(slots) == 1 else 's', ', '.join(map(str, slots)))))
    # (a saved look naming it: walls given the look afterwards keep their look's own there until it is restored)
    import saved_looks
    for row in store.list('look') if store is not None else []:
        if row.get('state') != 'ok':
            continue
        try:
            record = store.load('look', row['id'])
        except _store().ProjectError:
            continue
        if aid in saved_looks.assets_of(record.get('choices')):
            out.append(dict(kind='look', id=row['id'], name=record.get('name'), where='its zones'))
    for kind, did, name, document in documents:
        if aid in made_materials.document_assets(document):
            out.append(dict(kind=kind, id=did, name=name, where="its made pieces' zones"))
    return out


def users_words(found):
    """The users in words, or ''."""
    return '; '.join('the %s %s (%s)' % (u['kind'], u['id'], u['where']) for u in found)


def facts(record, files):
    """What is said of a material (the module's notes): dict(pictures {role: dict(file, kind, width, height, alpha)},
    built {role of the game's: [w, h]}, uses, weight)."""
    import material_weight
    pictures = {}
    for role, name in (record.get('pictures') or {}).items():
        f = picture_file.header(files[name])
        pictures[role] = dict(file=name, kind=f['kind'], width=f['width'], height=f['height'], alpha=f['alpha'])
    built = material_pictures.sizes(record, files)
    return dict(pictures=pictures, built=built, uses=material_pictures.uses(record),
                weight=material_weight.card(record, files))


__all__ = ['FIELDS', 'GREENS', 'ROLES', 'SIZE_LIMITS', 'changed', 'check_picture', 'facts', 'made', 'users', 'users_words',
           'validate']
