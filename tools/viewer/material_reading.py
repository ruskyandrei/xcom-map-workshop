"""The reading of pictures given together to make a material (the asset library plan, 10.1 and 10.6; mock 5B with 5A's
reading on the drop zone; stage L4b): which picture is taken for which role of the record (material_assets.ROLES:
colour, normal, a packed mask, or grey pictures of shine, metal and glow) and why, by its file name first and by its
content where the name says nothing; the normal map's green as its name says it (picture_file.green_guess) or the
default, DirectX; each picture the one reader refuses, with its code and remedy (material_assets.check_picture, on
picture_file.header); and each one left out, with why (an occlusion or height picture: the bake gives the shading; a
second picture for a role taken already). The page shows it on the drop zone before the material view opens, the view
takes its roles, and the user changes any of them there by a drop on a picture's slot.

    by_name(name)            (role, why) the file name says: a role of the record, 'roughness' (a shine picture read
                             turned over: material_assets' `roughness`), 'left' (one the material does not use), or
                             None where it says nothing
    by_content(facts, pixels)   (role, why) of a picture whose name says nothing: a normal map, a grey, or colour
    read(pictures)           pictures [(key, file name, bytes)] -> dict(rows [{key, fileName, bytes, kind, width,
                             height, alpha, role, by (name | content), why, roughness?, left?, refused?}], roles {role:
                             key}, roughness (bool), normal {green, by, why} or None, name (proposed, from the files'
                             common stem), notes [{code, words}]): every picture once, in the order given
"""
import re
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))     # tools/paths.py
import paths  # noqa: E402
paths.use('bake')
import picture_file  # noqa: E402

# what a file name's last words say, in this order (the first that matches a word of the name's end); `left` a picture
# the material does not use, with why
NAMES = (
    ('normal', re.compile(r'^(normal|normals|nrm|nor|norm|nml|nm|n|normaldx|normalgl|normal_?dx|normal_?gl|normalmap)$'),
     'a normal map'),
    ('roughness', re.compile(r'^(rough|roughness|rgh)$'), 'a roughness picture: turned over into shine, the game\'s shine '
                                                       'being the other way'),
    ('shine', re.compile(r'^(gloss|glossiness|shine|shininess|spec|specular|smooth|smoothness)$'), 'a shine picture'),
    ('metal', re.compile(r'^(metal|metallic|metalness|met)$'), 'a metal picture'),
    ('glow', re.compile(r'^(emissive|emission|emit|glow|illum|illumination|selfillum)$'), 'a glow picture'),
    ('mask', re.compile(r'^(mask|spc_ems|packed|spcemsmpcopc)$'), 'a packed mask (red shine, green glow, blue metal)'),
    ('colour', re.compile(r'^(basecolou?r|base_colou?r|colou?r|col|diffuse|diff|albedo|base|dif|d|c|rgb)$'),
     'a colour picture'),
    ('left', re.compile(r'^(ao|ambientocclusion|occlusion|occ|cavity)$'), 'an occlusion picture: not used, the bake '
                                                                        'gives the shading'),
    ('left', re.compile(r'^(height|disp|displacement|bump|depth|parallax)$'), 'a height picture: not used, the game\'s '
                                                                             'material reads no height'),
    ('left', re.compile(r'^(opacity|alpha|transparency)$'), 'an opacity picture: not used, a material from pictures is '
                                                          'opaque'),
    ('left', re.compile(r'^(orm|arm|rma|mra)$'), 'an occlusion, roughness and metal picture packed in glTF\'s order, not '
                                               'the game\'s: give the roughness and metal as grey pictures'),
)
ROLE_WORDS = dict(colour='colour', normal='normal map', mask='packed mask', shine='shine', metal='metal', glow='glow',
                  roughness='roughness')
GREYS = ('shine', 'metal', 'glow')


def _words(name):
    """A file name's words, last first: its stem split at _ - . and spaces and where a capital starts a word."""
    stem = str(name or '').replace('\\', '/').rsplit('/', 1)[-1].rsplit('.', 1)[0]
    split = re.sub(r'(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', ' ', stem)
    return [w for w in re.split(r'[_\-. ]+', split) if w]


def by_name(name):
    """(role, why) its file name says (the module's notes)."""
    words = _words(name)
    # (the last two run together first, "BaseColor", "Normal_DX"; then the last word, then the one before it)
    tries = []
    if len(words) >= 2:
        tries += [words[-2] + words[-1], words[-2] + '_' + words[-1]]
    if words:
        tries.append(words[-1])
    if len(words) >= 2:
        tries.append(words[-2])
    for word in tries:
        for role, rx, why in NAMES:
            if rx.match(word.lower()):
                return role, 'its name ends %s: %s' % (word.replace('_', ''), why)
    return None, 'its name says nothing of what it is'


def by_content(facts, pixels):
    """(role, why) of a picture by what it holds: a normal map (its texels unit vectors leaning out of the face, blue
    high, red and green round the middle), a grey (its channels alike: shine, unless its name says another grey), else
    colour. `pixels` (h, w, 4) in 0..1, or None (its header alone: colour)."""
    if pixels is None:
        return 'colour', 'it has colour'
    import numpy as np
    step = max(1, int(max(pixels.shape[:2]) // 128))
    p = np.asarray(pixels[::step, ::step, :3], np.float64).reshape(-1, 3)
    mean = p.mean(0)
    vec = p * 2.0 - 1.0
    unit = np.abs(np.linalg.norm(vec, axis=1) - 1.0) < 0.2
    if mean[2] > 0.7 and abs(mean[0] - 0.5) < 0.12 and abs(mean[1] - 0.5) < 0.12 and unit.mean() > 0.8:
        return 'normal', 'it holds a normal map\'s blue: unit vectors leaning out of the face'
    spread = np.abs(p[:, 0] - p[:, 1]).mean() + np.abs(p[:, 1] - p[:, 2]).mean()
    if spread < 0.02:
        return 'shine', 'it is grey: taken as shine (drop it on Metal or Glow if it is one of those)'
    return 'colour', 'it has colour'


def proposed_name(names):
    """A name for the material from the files' common stem: "DuneSand_BaseColor" and "DuneSand_NormalDX" give "Dune
    sand"; none in common, the first file's first words."""
    stems = [_words(n) for n in names if n]
    if not stems:
        return 'New material'
    common = []
    for parts in zip(*stems):
        if all(p.lower() == parts[0].lower() for p in parts):
            common.append(parts[0])
        else:
            break
    words = common or [w for w in stems[0] if by_name(w)[0] is None][:3] or stems[0][:2]
    if len(stems) == 1:
        # (one file: its words less the role its name ends with, "Limewash_BaseColor" giving "Limewash")
        words = stems[0]
        for cut in (2, 1):
            said = ''.join(words[-cut:]).lower()
            if len(words) > cut and any(rx.match(said) for _, rx, _ in NAMES):
                words = words[:-cut]
                break
    text = ' '.join(words).strip() or 'New material'
    return (text[0].upper() + text[1:].lower())[:120]


def read(pictures):
    """The reading of pictures given together (the module's notes)."""
    rows, roles, notes = [], {}, []
    roughness = False
    for key, name, data in pictures:
        row = dict(key=key, fileName=name, bytes=len(data))
        rows.append(row)
        kind = picture_file.kind_of(data)
        try:
            # (its kind told by its bytes, held to the name's: material_assets.check_picture's rule)
            if kind is None:
                raise picture_file.PictureError('picture-kind', '%s is not a PNG, JPEG, TGA or DDS picture (told by its '
                                                'bytes)' % (name or 'it'), picture_file.SAVE_AS)
            facts = picture_file.header(data)
        except picture_file.PictureError as error:
            row.update(role=None, refused=dict(code=error.code, words=error.words, remedy=error.remedy, **error.numbers))
            continue
        row.update(kind=facts['kind'], width=facts['width'], height=facts['height'], alpha=facts['alpha'])
        role, why = by_name(name)
        by = 'name'
        if role is None:
            try:
                pixels = picture_file.read(data)['pixels']
            except picture_file.PictureError as error:
                row.update(role=None, refused=dict(code=error.code, words=error.words, remedy=error.remedy))
                continue
            role, why = by_content(facts, pixels)
            by = 'content'
        if role == 'left':
            row.update(role=None, by=by, why=why, left=why)
            continue
        turned = role == 'roughness'
        role = 'shine' if turned else role
        taken = roles.get(role)
        clash = None
        if taken is not None:
            clash = 'another picture was taken as the %s (%s)' % (ROLE_WORDS[role], next(r['fileName'] for r in rows
                                                                                       if r['key'] == taken))
        elif role == 'mask' and any(g in roles for g in GREYS):
            clash = 'grey pictures were taken for shine, metal or glow: a packed mask or the greys, not both'
        elif role in GREYS and 'mask' in roles:
            clash = 'a packed mask was taken: a packed mask or the greys, not both'
        if clash:
            row.update(role=None, by=by, why=why, left='left out: %s' % clash)
            continue
        roles[role] = key
        row.update(role=role, by=by, why=why)
        if turned:
            row['roughness'] = True
            roughness = True
    normal = None
    if 'normal' in roles:
        nrow = next(r for r in rows if r['key'] == roles['normal'])
        green, why = picture_file.green_guess(nrow['fileName'])
        normal = dict(green=green or 'directx', by='name' if green else 'default',
                      why=why if green else 'nothing says which way its green runs: taken as DirectX, the game\'s own')
    if 'colour' not in roles:
        notes.append(dict(code='material-colour', words='no picture was taken as its colour: a material needs one; drop '
                                                        'it on the Colour slot'))
    if any(r.get('alpha') for r in rows if r.get('role') == 'colour'):
        notes.append(dict(code='material-alpha', words='its colour picture has an alpha, which is not read: a material '
                                                       'from pictures is opaque'))
    return dict(rows=rows, roles=roles, roughness=roughness, normal=normal,
                name=proposed_name([r['fileName'] for r in rows if r.get('role')] or [r['fileName'] for r in rows]),
                notes=notes)


__all__ = ['GREYS', 'NAMES', 'by_content', 'by_name', 'proposed_name', 'read']
