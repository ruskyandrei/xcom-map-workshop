"""Which slots of a made piece each of its zones draws in (the asset library plan, 11.2 as its section 35 corrects it;
stage M2's second half): the table the compiler writes a named material's slots by, the Build checks, and the page
binds the material on (web/made_zones.js, on tests/made_zone_cases.json).

A zone is what a look draws in one or more of its slots (tools/viewer/made_materials.py names them). Nothing here
makes a slot or a section: a named material takes the slots the look already draws that zone in (section 35: the
mesh's sections change only with the split wall, stage M3). So a zone whose slot another zone draws in too gives its
material to both, and the table says so.

A look's zone table, from its recipe (look_zones):

    a wall      faces {A, B}: each side's face slots, bottom to top (a look splits a face at its storeys: a band at its
                foot, then the rest; wall_profile.as_measured, frac_wall.Profile.surface); trims {A, B}: the slots of
                each side's other strips (trims, ledges); caps: the top's and the bottom's slots; interior: the inside
                faces' slot; sections: the look's slot count
    a slab      top, underside, edge (each one slot: a look without its own edge slot draws its edges in its top's),
                sections
    a ground shape   top (its one slot: its top and its sides), sections

A piece's zones (piece_slots), every one, named or not:

    a wall      'A.surface' and 'B.surface': the face slots of the side each face shows, of the look it shows (a face of
                another look: that look's slots after the wall's own, at its offset, wall_profile.faced's order: face A's
                look first, one look once); 'A.band' and 'B.band': the first of them, where the face has two or more;
                'A.trim' and 'B.trim': the slots of that face's trims (of the look its trims come from: the look it
                shows, or the side its `trims` names, another look's after the faces' looks; none for 'none') that no
                face draws in; 'caps': the top's and the bottom's slots no face draws in; 'trim': every trim and cap
                slot no face draws in, both faces' and the caps (a trim drawn in a face's slot goes with that face);
                'inside': the interior slot
    a slab      'top', 'underside'
    a ground shape   'top'

A named zone's slots (named_slots): its own, a face's surface less its band where the band is named too. A slot two
named zones take goes to the first in made_materials.ZONE_ORDER, the other losing it (`lost`) unless it names the same
material; a slot a zone that names nothing draws in too shows the material there (`shared`). A zone with no slots (a
band on a face of one slot, a face of trims only) takes nothing (`empty`).

  look_zones(kind, R)                 the look's table
  wall_slots(own, sides, others, own_mesh)   a wall's zones ({zone: [slots]}); `sides` the faces' bases, `others` {mesh:
                                      table} of the looks its faces show
  piece_slots(kind, own, sides, others, own_mesh)   any kind's
  named_slots(zones, named)           [dict(zone, path, slots, shared, lost, empty)] for `named` [(zone, path)]
"""
import wall_profile

ORDER = ('A.surface', 'A.band', 'A.trim', 'B.surface', 'B.band', 'B.trim', 'trim', 'top', 'underside', 'inside')


def look_zones(kind, R):
    """A look's zone table (the module's words) from its recipe `R`: a wall's measured or Bar recipe (as_measured), a
    slab's (frac_slab.look_of's), a ground shape's (ground.look_of's)."""
    if kind == 'fracWall':
        if not wall_profile.measured(R):
            R = wall_profile.as_measured(R)
        slots = R.get('slots') or {}
        faces = {X: [int(s) for s in slots.get('side' + X) or []] for X in 'AB'}
        trims = {X: sorted({int(s['slot']) for s in R['strips'][X] if not s.get('face') and s.get('slot') is not None})
                 for X in 'AB'}
        caps = sorted({int(c['slot']) for c in (R.get('caps') or {}).values() if c and c.get('slot') is not None})
        interior = slots.get('interior')
        return dict(faces=faces, trims=trims, caps=caps, interior=None if interior is None else int(interior),
                    sections=int(R.get('sections', 6)))
    if kind == 'fracSlab':
        s = R['slots']
        top = int(s['top'])
        edge = int(s.get('edge', top)) if 'uv' in R else top
        return dict(top=[top], underside=[int(s['underside'])], edge=[edge], sections=int(R.get('sections', 2)))
    if kind == 'ground':
        return dict(top=[int(R.get('slot', 0))], sections=int(R.get('sections', 1)))
    raise ValueError('a made piece of an unknown kind %r' % (kind,))


def _shown(sides, X, own_mesh):
    """What face X shows: (None, side) of the wall's own look, or (mesh, side) of another."""
    v = (sides or {}).get(X, X)
    if isinstance(v, dict):
        mesh = v['look']['mesh']
        return (None, v['side']) if mesh == own_mesh else (mesh, v['side'])
    return None, v


def wall_slots(own, sides, others, own_mesh=None, trims=None):
    """{zone: [slots]} of a wall (the module's words): `own` its look's table, `sides` its faces' bases
    ({A?, B?}: a letter or {look: {mesh}, side}, made_materials.bases'), `others` {mesh: table} of the other looks its
    faces show and its faces' trims come from, `own_mesh` its own look's donor mesh (a face naming it is the wall's own),
    `trims` its faces' trims ({A?, B?}: 'none', a letter or {look: {mesh}, side}, made_materials.trims_of'; a face left
    out takes what it shows). A face's trims of another look are that look's slots after the faces' looks (one look's
    once: wall_profile.faced's order); 'none' takes the face's trims away; a face whose look draws no face of its own on
    its side keeps its look's trims, whatever it names. KeyError for a look `others` lacks."""
    total, offsets, face, trims_of, interiors = int(own['sections']), {}, {}, {}, set()
    if own.get('interior') is not None:
        interiors.add(own['interior'])
    for X in 'AB':
        mesh, S = _shown(sides, X, own_mesh)
        if mesh is None:
            face[X] = list(own['faces'][S])
            trims_of[X] = set(own['trims'][S])
            continue
        L = others[mesh]
        if mesh not in offsets:
            offsets[mesh] = total
            total += int(L['sections'])
        off = offsets[mesh]
        face[X] = [s + off for s in L['faces'][S]]
        trims_of[X] = {s + off for s in L['trims'][S]}
        if L.get('interior') is not None:
            interiors.add(L['interior'] + off)
    for X in 'AB':
        t = (trims or {}).get(X)
        if t is None:
            continue
        if t == wall_profile.NO_TRIMS:
            if face[X]:
                trims_of[X] = set()
            continue
        mesh, S = _shown({X: t}, X, own_mesh)
        if mesh is None:
            L, off = own, 0
        else:
            L = others[mesh]
            if mesh not in offsets:
                offsets[mesh] = total
                total += int(L['sections'])
            off = offsets[mesh]
            if L.get('interior') is not None:
                interiors.add(L['interior'] + off)
        if face[X]:
            trims_of[X] = {s + off for s in L['trims'][S]}
    drawn = set(face['A']) | set(face['B'])
    out = {}
    for X in 'AB':
        out[X + '.surface'] = face[X]
        out[X + '.band'] = face[X][:1] if len(face[X]) >= 2 else []
        out[X + '.trim'] = sorted(trims_of[X] - drawn - interiors)
    caps = set(own['caps'])
    out['caps'] = sorted(caps - drawn - interiors)
    out['trim'] = sorted((caps | trims_of['A'] | trims_of['B']) - drawn - interiors)
    out['inside'] = [own['interior']] if own.get('interior') is not None else []
    return out


def piece_slots(kind, own, sides=None, others=None, own_mesh=None, trims=None):
    """{zone: [slots]} of a made piece of `kind` (the module's words)."""
    if kind == 'fracWall':
        return wall_slots(own, sides, others or {}, own_mesh, trims)
    if kind == 'fracSlab':
        return {'top': list(own['top']), 'underside': list(own['underside'])}
    return {'top': list(own['top'])}


def named_slots(zones, named):
    """[dict(zone, path, slots, shared, lost, empty)] for the named zones `named` [(zone, path)] of a piece whose zones
    are `zones` (piece_slots'): each zone's slots by the module's rule, in ORDER; `shared` the zones naming nothing (or
    another material) that draw in one of its slots too, `lost` its slots an earlier zone took with another material,
    `empty` true where it has no slot."""
    paths = dict(named)
    taken = {}          # slot -> (zone, path) that took it
    out = []
    for zone in [z for z in ORDER if z in paths] + [z for z, _ in named if z not in ORDER]:
        path = paths[zone]
        slots = list(zones.get(zone) or [])
        X = zone.split('.')[0] if '.' in zone else None
        if zone.endswith('.surface') and (X + '.band') in paths:
            band = zones.get(X + '.band') or []
            slots = [s for s in slots if s not in band]
        kept, lost = [], []
        for s in slots:
            if s in taken and taken[s][1] != path:
                lost.append(s)
            else:
                kept.append(s)
                taken.setdefault(s, (zone, path))
        out.append(dict(zone=zone, path=path, slots=kept, lost=lost, empty=not zones.get(zone), shared=[]))
    for row in out:
        mine = set(row['slots'])
        own_face = row['zone'].split('.')[0] + '.surface' if row['zone'].endswith('.band') else None
        face_trim = row['zone'].endswith('.trim')
        for other in ORDER:
            if other in (row['zone'], 'inside', own_face) or other.endswith('.band'):
                continue
            # (the wall's trims hold each face's: a face's trims share with the other face's and the caps, not with
            # the whole they are part of)
            if (row['zone'] == 'trim' and other.endswith('.trim')) or (face_trim and other == 'trim'):
                continue
            if mine & set(zones.get(other) or []) and paths.get(other) != row['path']:
                row['shared'].append(other)
        if face_trim and mine & set(zones.get('caps') or []) and paths.get('trim') != row['path']:
            row['shared'].append('caps')
    return out


__all__ = ['ORDER', 'look_zones', 'wall_slots', 'piece_slots', 'named_slots']
