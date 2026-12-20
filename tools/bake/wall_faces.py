"""The donors of a made wall's faces that show a side of another look (the wall faces from any look plan, 3.2: a free
wall's `sides` naming {look, side}; wall_profile.faced builds the mesh, that look's slots after the wall's own).

Such a face draws in its look's materials and takes its paint from its look's donor: the placing the catalogue
measured (looks.entry: its map and actor). That donor's component binds every slot of its mesh (Materials: on the 344
catalogued looks, 30 November 2026, each donor's own list, as long as its mesh's sections, all forced exports of its
map), so the copy's Materials become the wall's own donor's followed by each face look's, in faced's order.

  face_donors(generated)            [dict(face, mesh, map, actor)] of a request's faces of another look
  foreign_donors(copies, map)       those of a native edit's copies whose donor is in another map than `map`
  skin_donors(copies, map)          the made shapes' skins whose look names another map: [dict(map, material, copy)]
                                    (made shells plan, section 5: brought as a wall face's look is)
  donor_materials(p, actor)         the donor actor's component's Materials (object references of `p`)
  stage(dest, donors, cooked, ...)  their materials brought into the map being staged (transplant.py), each once: an
                                    actor's every material, or the one a skin's look names
  face_inputs(p, item, built)       what frac_walls.add_walls needs of each face: its materials in `p`, its paint
"""
from pathlib import Path

import looks
import wall_profile

LEVEL = 'TheWorld.PersistentLevel.'


class FaceError(ValueError):
    """A face's look can't be had: not catalogued, its donor gone from its map, a material not in the staged map."""


def face_donors(generated):
    """The faces of a generated wall request (`generated`, {kind 'fracWall', wall}) that show a side of another look:
    [dict(face, mesh, map, actor)], each look's donor placing from the catalogue (FaceError for a look none holds);
    [] for any other request."""
    if not isinstance(generated, dict) or generated.get('kind') != 'fracWall' or not isinstance(generated.get('wall'), dict):
        return []
    try:
        others = wall_profile.other_faces(generated['wall'].get('sides'))
        trims = wall_profile.face_trims(generated['wall'].get('trims'))
    except ValueError:
        return []
    out = []
    for X, (look, _) in sorted(others.items()):
        e = looks.entry('wall', look['mesh'])
        if e is None:
            raise FaceError("a wall's face %s shows a side of %s, which no catalogue of this editor holds" % (X, look['mesh']))
        out.append(dict(face=X, mesh=look['mesh'], map=e['map'], actor=e['actor']))
    # (the looks a face's trims come from, each once and only where no face shows it: wall_profile.faced's
    # '<face>.trims' entries)
    for X, value in sorted(trims.items()):
        if value == wall_profile.NO_TRIMS or value[0] is None or any(d['mesh'] == value[0]['mesh'] for d in out):
            continue
        e = looks.entry('wall', value[0]['mesh'])
        if e is None:
            raise FaceError("a wall's face %s takes its trims from %s, which no catalogue of this editor holds"
                            % (X, value[0]['mesh']))
        out.append(dict(face=X + '.trims', mesh=value[0]['mesh'], map=e['map'], actor=e['actor']))
    return out


def foreign_donors(copies, map_name):
    """The face donors (face_donors') of the native edit's `copies` whose donor is in another map than `map_name`
    (any case): [dict(face, mesh, map, actor, copy: the copy's actor)]."""
    out = []
    for c in copies or []:
        for d in face_donors(c.get('generated')):
            if d['map'].lower() != str(map_name).lower():
                out.append(dict(d, copy=c.get('actor')))
    return out


def skin_donors(copies, map_name):
    """The skins of the native edit's made shapes (`copies` whose request is {kind 'shell'}) whose look names another
    map than `map_name` (made_shell.skin_looks): [dict(map, material, copy: the copy's actor)]. A skin's look names its
    material through a game mesh of its map; that material is brought from there as a face look's are, so a made
    shape builds in any map, not only one that already holds its materials."""
    import made_shell
    out = []
    for c in copies or []:
        for d in made_shell.skin_looks(c.get('generated'), map_name):
            out.append(dict(d, copy=c.get('actor')))
        # a placed model's material is a copy of the control instance (material_control.py), brought from its map as a
        # skin's material is where the map being built is another (the asset library plan, 8.3)
        if (c.get('generated') or {}).get('kind') == 'model':
            import material_control
            if material_control.MAP.lower() != str(map_name).lower():
                row = dict(map=material_control.MAP, material=material_control.MATERIAL, copy=c.get('actor'))
                if not any(r.get('material') == row['material'] and r['map'] == row['map'] for r in out):
                    out.append(row)
                # (and the master of each slot written by a recipe on another base, its wreck's slots' too, which the
                # wreck's mesh draws in on the same copy: material_bases.needs; KB-171)
                import material_bases
                build = c['generated'].get('build') or {}
                wreck = (build.get('breaks') or {}).get('wreck') or {}
                for m, path in material_bases.needs(list(build.get('slots') or []) + list(wreck.get('slots') or []),
                                                    map_name):
                    if not any(r.get('material') == path and r['map'] == m for r in out):
                        out.append(dict(map=m, material=path, copy=c.get('actor')))
    # (and the masters the materials made from pictures are written on: custom_materials.donors)
    import custom_materials
    for row in custom_materials.donors(copies, map_name):
        if not any(r.get('material') == row['material'] and r['map'] == row['map'] for r in out):
            out.append(row)
    return out


def donor_component(p, actor):
    """The donor actor's (by name, in package `p`'s level) FracturedStaticMeshComponent: (actor export, component
    export). FaceError where it isn't there."""
    a = p.by_name.get(LEVEL + actor)
    comp = p.own(a, 'FracturedStaticMeshComponent') if a else None
    if not comp:
        raise FaceError('%s has no fracturing wall %s' % (Path(p.path).name, actor))
    return a, comp


def donor_materials(p, actor):
    """The materials the donor actor's component binds, slot by slot (object references of `p`)."""
    _, comp = donor_component(p, actor)
    return p.refs(p.effective(comp, 'Materials'))


def stage(dest, donors, cooked, schema, donor_class, donor_file):
    """The materials of each face donor of another map (`donors`, foreign_donors': every material of its actor) and of
    each made shape's skin of another map (skin_donors': the material it names) brought into the map `dest`
    (transplant.Destination) grows, as assets with what they refer to, each once and only where the map has none of
    that path (transplant.bring with assets). `donor_class` and `donor_file` are transplant's Donor and donor_file.
    Returns (report rows [dict(map, file, actors, skins (the materials skins named), materials, objectsBrought,
    objectsReused, bytes, brought)], {map: its file}). The materials are found and brought by material_source's rule
    for a pinned source: the look's map, what the map being staged holds not brought again."""
    import material_source
    import transplant
    rows, files = [], {}
    by_map = {}
    for d in donors:
        by_map.setdefault(d['map'].lower(), []).append(d)
    for key in sorted(by_map):
        group = by_map[key]
        path = donor_file(cooked, group[0]['map'])
        files[group[0]['map']] = str(path)
        donor = donor_class(path, schema)
        wanted = []
        for actor in dict.fromkeys(d['actor'] for d in group if d.get('actor')):
            try:
                refs = donor_materials(donor.p, actor)
            except FaceError as error:
                raise transplant.DonorError('donor-changed', str(error)) from None
            material_source.missing(dest, donor, refs, wanted)
        for material in dict.fromkeys(d['material'] for d in group if d.get('material')):
            ref = material_source.find(donor.p, material)
            if not ref:
                raise transplant.DonorError('donor-changed', '%s holds no material %s, which a made shape\'s skin names'
                                            % (path.name, material))
            material_source.missing(dest, donor, [ref], wanted)
        row = dict(map=path.stem, file=str(path), actors=sorted({d['actor'] for d in group if d.get('actor')}),
                   skins=sorted({d['material'] for d in group if d.get('material')}), materials=len(wanted),
                   objectsBrought=0, objectsReused=0, bytes=0, brought=[])
        if wanted:
            r = material_source.bring_roots(dest, donor, wanted)
            row.update(objectsBrought=len(r['brought']), objectsReused=r['reused'], bytes=r['bytes'], brought=r['brought'])
        rows.append(row)
    return rows, files


def face_inputs(p, item, built, opened=None):
    """What frac_walls.add_walls needs of each face of a made wall that shows another look (`built`, frac_wall.build's,
    its `faces`): {face: dict(f (faced's record), materials (references of `p`, the map being grown's source), paint
    (frac_walls.donor_paint's, or None))}. The donor is read from `p` when it is in that map, else from its map's file
    (`item['faceFiles']`, transplant's: {map: file}), opened once (`opened`, {file: Package}). FaceError for a donor
    or material that can't be found."""
    import frac_walls
    import gen_mesh
    from package import Package
    faces = built.get('faces') or {}
    if not faces:
        return {}
    donors = {d['face']: d for d in face_donors(item['generated'])}
    files = item.get('faceFiles') or {}
    opened = {} if opened is None else opened
    here = Path(p.path).stem.lower()
    out = {}
    for X, f in faces.items():
        d = donors.get(X)
        if d is None:
            raise FaceError("a wall's face %s has no donor" % X)
        if d['map'].lower() == here:
            q = p
        else:
            file = files.get(d['map']) or next((v for k, v in files.items() if k.lower() == d['map'].lower()), None)
            if not file:
                raise FaceError("the map %s, where face %s's look %s comes from, was not staged" % (d['map'], X, d['mesh']))
            q = opened.get(file) or opened.setdefault(file, Package(file))
        _, comp = donor_component(q, d['actor'])
        refs = q.refs(q.effective(comp, 'Materials'))
        if q is p:
            materials = list(refs)
        else:
            materials = []
            for ref in refs:
                path = q.name(ref)
                found = p.by_name.get(path) if ref > 0 else None
                if not found:
                    raise FaceError("face %s's material %s, of %s, is not in the staged map" % (X, path, d['map']))
                materials.append(found)
        mesh = q.own(comp, 'StaticMesh') or q.effective(comp, 'StaticMesh', None)
        paint = frac_walls.donor_paint(q, comp, gen_mesh.read(q, mesh))
        out[X] = dict(f=f, donor=d, materials=materials, paint=paint)
    return out


def materials_list(body, n_body, inputs):
    """The copy's Materials: the wall's own donor's (`body`, cut or filled to its `n_body` slots with its first) and
    each face look's after it, at its first slot (faced's `offset`), one look's once."""
    out = list(body[:n_body]) + [body[0] if body else 0] * max(0, n_body - len(body))
    for X in sorted(inputs, key=lambda k: inputs[k]['f']['offset']):
        f = inputs[X]['f']
        if f['offset'] < len(out):
            continue            # (a look already listed for the other face)
        mats = inputs[X]['materials']
        out += list(mats[:f['sections']]) + [mats[0] if mats else 0] * max(0, f['sections'] - len(mats))
    return out
