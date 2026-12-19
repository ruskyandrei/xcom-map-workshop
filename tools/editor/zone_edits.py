"""Game materials named on a made piece's zones, for the compiler (the asset library plan, 11.1 and 11.2 as its sections
35, 39 and 41 correct them; stage M2's second half).

A free-form wall, floor, roof or ground shape may name a game material by its path on each of its zones
(tools/viewer/made_materials.py: the record's one rule, every side's). The made family (made_edits.free_generated)
hands each such piece here once its numbers are put into the Build's form, and this family:

- names a material made from the user's pictures as it names a game one, judged by the build's capture of it and its
  use's base (custom_zones.py: one it can't serve left to the look with a warning naming the use and the remedy);
- leaves to the look's own material, with a warning naming the piece, the zone, the material and the reason, every zone
  the rule leaves (a zone not offered yet), every material the fitness rule does not offer
  on that kind of piece (tools/viewer/material_fit.py: refused or unknown, an `offered` one only goes on) and one the
  install's maps do not hold; and all of them where the cache has no index of the game's materials (what makes it is
  said: the Build does not guess);
- gives each zone left its look's slots (tools/bake/made_zones.py: no slot is made; a slot two zones draw in goes to
  the first, the other warned of; a zone the look draws on no slot of its own, a band on a face of one slot, warned);
- writes the copy's rows (`materialSlots`, [{slot, material: {path}, destroyed?: {path} | None}], slot by slot; a
  fracturing piece's `destroyed` the material's own twin where the game's maps give it one, else None: no entry, the
  named material kept when broken; never the donor's, F-592, F-599), which the Build gives a source and brings
  (tools/bake/material_source.py) and the copier writes (frac_walls.named_slots);
- maps a zone: its own `mapping`; else the piece's mapping of that surface; else, for a material that tiles (its index
  entry's tiling and repeat, F-463), its repeat aligned to the world, so it runs on across joins; else its look's own.
  A wall face's zone is mapped by its slots (`slotMapping` [{face, slots, surface}] in the Build's numbers: frac_wall
  maps those faces, a fit across the zone's own height), a slab's top or underside and a ground shape's top (with its
  sides) by the piece's own surfaces (`mapping`). A wall's inside (the faces a break shows) is mapped by its material's
  own repeat in game units (`insideMapping`, a surface: frac_wall.mapped_inside lays it by each face's own plane;
  inside_mapping), since stage M3b (KB-153: before, they kept the look's mapping, the whole texture over each face).

The table of materials is the Build's capture (material_source.capture: the compiler's `materials`), or one this family
captures from the library's cache and install when it is given none (the map maker's compile). The report's
`namedMaterials` has a row a zone: {piece, zone, material, status (named | refused | unknown | missing | left | empty
| lost), words, slots, destroyed, mapping (own | piece | material | look), use, notes}, and `namedTable` {indexed, stale,
notes}. A wall's zones other than its faces and its inside (the trim; the caps and ends a later stage offers) keep the
look's mapping. A face's trims (`A.trim`, `B.trim`, stage M3b) keep their strips' own mapping too, and go on the slots
of the trims the face's `trims` names (made_zones.wall_slots). `page_answer` is the same lowering for the page (POST
/materials/zones.json): the slots' paths and the mappings its mesh is made with.
"""
import frac_slab
import frac_wall
import ground as ground_shapes
import looks
import made_materials
import made_zones
import material_fit
import wall_profile

USE = {'fracWall': 'fracturing', 'fracSlab': 'fracturing', 'ground': 'ground'}
KEY = {'fracWall': 'wall', 'fracSlab': 'slab', 'ground': 'ground'}
FRACTURING = ('fracWall', 'fracSlab')
WORDS = {'A.surface': "face 1's surface", 'A.band': "face 1's band", 'A.trim': "face 1's trims", 'B.surface': "face 2's surface",
         'B.band': "face 2's band", 'B.trim': "face 2's trims", 'trim': 'trim', 'top': 'top', 'underside': 'underside',
         'inside': 'inside faces', 'caps': 'caps', 'ends': 'ends', 'edges': 'edges', 'sides': 'sides'}


INSIDE_REPEAT = 192.0      # game units: an inside's repeat for a named material that gives none (a storey's height)


def inside_mapping(fit):
    """A wall's faces inside it in a named material (stage M3b, KB-153): its repeat in game units each way, laid by each
    face's own plane (frac_wall.mapped_inside), so a pattern keeps its size on every cut face: a game material's uses'
    repeat, a material from pictures' own (custom_zones.mapping_of's surface), INSIDE_REPEAT along an axis it gives
    none on (it does not tile there, or its uses give none). Not aligned to the world: a face inside a wall has no
    neighbour to line up with."""
    s = fit.get('surface') or {}
    if 'surface' in fit:
        u = s['u'] if s.get('mode') == 'size' and s.get('u') else INSIDE_REPEAT
        v = s['v'] if s.get('modeV', s.get('mode')) == 'size' and s.get('v') else INSIDE_REPEAT
    else:
        r = fit.get('repeat') or {}
        u, v = (round(float(r[k]), 2) if r.get(k) else INSIDE_REPEAT for k in ('u', 'v'))
    return dict(mode='size', u=u, v=v)


def default_mapping(fit):
    """A tiling material's mapping by default (F-463: its uses' repeat, the made piece's own coordinates set it): its
    repeat in game units along u and v, aligned to the world; None for one that does not tile or has no repeat. A
    material from pictures gives its own (custom_zones.mapping_of: its repeat, fitted once across where it repeats
    along only)."""
    if 'surface' in fit:
        return dict(fit['surface']) if fit['surface'] else None
    r = fit.get('repeat') or {}
    if fit.get('tiling') != 'tiles' or not r.get('u') or not r.get('v'):
        return None
    return dict(mode='size', u=round(float(r['u']), 2), v=round(float(r['v']), 2), world=True)


class ZoneEdits:
    def __init__(self, compiler, materials=None):
        self.c = compiler
        self.given = materials
        self.table = None
        self.rows = []

    # ---------------------------------------------------------------- the table
    def captured(self):
        """The table of the materials the document names (the given capture, else one taken now from the library's
        cache and install), read once."""
        if self.table is None:
            if self.given is not None:
                self.table = self.given
            elif self.c.library is not None:
                import material_source
                self.table = material_source.capture(self.c.library.cache, self.c.library.game,
                                                     made_materials.document_paths(self.c.doc), self.c.library.imported)
            else:
                self.table = dict(indexed=False, entries={}, twins={}, notes=[dict(
                    code='materials-not-scanned', words="no index of the game's materials was given to this compile, so "
                    "no named material is judged: a made piece keeps its look's own material on every zone that names "
                    "one")])
        return self.table

    def report(self):
        if not self.rows:
            return {}
        t = self.table or {}
        return dict(namedMaterials=self.rows, namedTable=dict(indexed=bool(t.get('indexed')), stale=bool(t.get('stale')),
                                                             notes=t.get('notes') or []))

    # ---------------------------------------------------------------- one piece
    def lower(self, rec, g, kind, numbers, name, where):
        """The Build's numbers of a made piece whose request `g` (as the record has it) names zones: `numbers` (its
        free numbers put into the Build's form, the zones stripped) with its zones' mappings (lowered), and its rows
        on the record (`_materialSlots`, which each of its copies takes: compiler.add); `numbers` itself where it
        names none or none is left. What lowered says is warned or noted, naming the piece."""
        if not made_materials.named(g):
            return numbers
        # (the piece by its own name: its label, else its actor)
        name = rec.get('label') or str(rec.get('actor') or name).split('.')[-1]
        import custom_zones
        out = lowered(kind, g, numbers, self.captured, custom_zones.Captured(self.c.model_edits.assets))
        actor = str(rec.get('actor') or '').split('.')[-1] or None
        self.rows += [dict(piece=name, actor=actor, id=rec.get('id'), **r) for r in out['rows']]
        for level, code, words, extra in out['messages']:
            getattr(self.c, level)(code, '%s%s' % (name, words), **extra, **where)
        if out['slots']:
            rec['_materialSlots'] = out['slots']
        return out['numbers']


def lowered(kind, g, numbers, table, custom=None):
    """A made piece's zones lowered for the Build and the page alike (the module's rules): dict(numbers (`numbers`,
    the request's free numbers put into the Build's form with its zones stripped, with its zones' mappings: a wall's
    `slotMapping`, a slab's or ground shape's `mapping.surfaces`), slots (the copy's rows by slot, [] where none is
    named), rows [{zone, material, status, words, ...}] a zone in the zones' order, messages [(warn | note, code, words
    after the piece's name, extra)]). `table`: the capture of the game materials, or a function giving it (asked only
    where a zone names one to judge). `custom`: a function giving a material from pictures' capture by its id
    (custom_zones.Captured: dict(state, record, digest, revision, reason)), None where none is had (every such zone
    left to its look, saying so)."""
    out = _lowered(kind, g, numbers, table, custom)
    out['rows'].sort(key=lambda r: made_materials.ZONE_ORDER.index(r['zone']))
    return out


def _lowered(kind, g, numbers, table, custom=None):
    import custom_zones
    out = dict(numbers=numbers, slots=[], rows=[], messages=[])
    named = made_materials.named(g)

    def row(zone, entry, status, words='', **more):
        out['rows'].append(dict(zone=zone, material=made_materials.path_of(entry) or entry.get('material'), status=status,
                                words=words, **more))

    def say(level, code, words, **extra):
        out['messages'].append((level, code, words, extra))
    left = {zone: (code, words) for zone, code, words in made_materials.left(g)}
    for zone, entry in named:
        if zone in left:
            code, words = left[zone]
            row(zone, entry, 'left', words)
            say('warn', code, "'s %s names %s: %s" % (WORDS[zone], _named(entry), words), zone=zone)
    named = [(z, e) for z, e in named if z not in left]
    # (materials from pictures, judged by their capture, apart from the game's, judged by the index)
    mine = [(z, e) for z, e in named if made_materials.asset_of(e)]
    named = [(z, e) for z, e in named if not made_materials.asset_of(e)]
    if not named and not mine:
        return out
    if named:
        table = table() if callable(table) else table
        if not table.get('indexed'):
            note = (table.get('notes') or [{}])[0]
            for zone, entry in named:
                row(zone, entry, 'unknown', note.get('words', ''))
            say('warn', note.get('code', 'materials-not-scanned'), ' names game materials on %s: %s' % (
                ', '.join(WORDS[z] for z, _ in named), note.get('words', '')))
            named = []
            if not mine:
                return out
    try:
        zones = zones_of(kind, numbers)
    except (looks.LookError, KeyError, ValueError, TypeError) as error:
        words = ("which slots its zones draw in is not known before the Build measures its look (%s), so it keeps its "
                 "look's own materials" % error)
        for zone, entry in named + mine:
            row(zone, entry, 'unknown', words)
        say('warn', 'materials-look', ' names %s on its zones: %s' % ('materials' if mine else 'game materials', words))
        return out
    kept = custom_zones.judged(kind, mine, custom, row, say, WORDS)
    for zone, entry in named:
        path = made_materials.path_of(entry)
        fit = material_fit.fitness(table['entries'].get(path), USE[kind], table.get('install'))
        if fit['status'] == 'offered':
            kept.append((zone, entry, fit))
            continue
        why = '; '.join(r['words'] for r in fit['reasons']) or fit['status']
        code = fit['reasons'][0]['code'] if fit['reasons'] else fit['status']
        status = 'missing' if code == 'not-indexed' else fit['status']
        row(zone, entry, status, why, use=USE[kind], reasons=[r['code'] for r in fit['reasons']])
        say('warn', 'material-%s' % status, "'s %s names %s, which the Build leaves off (the piece keeps its look's own "
            "material there): %s" % (WORDS[zone], path, why), zone=zone, material=path)
    if not kept:
        return out
    kept.sort(key=lambda k: made_materials.ZONE_ORDER.index(k[0]))
    rows = made_zones.named_slots(zones, [(z, custom_zones.key_of(e)) for z, e, _ in kept])
    slots, slot_maps, inside = {}, [], None
    mapping = dict((numbers.get('mapping') or {}).get('surfaces') or {})
    out_mapping = dict(mapping)
    for (zone, entry, fit), r in zip(kept, rows):
        # (a material from pictures by its name, its slot rows naming the asset: custom_zones.py)
        path = fit.get('label') or r['path']
        if r['empty'] or not r['slots']:
            why = (empty_words(kind, zone) if r['empty'] else "an earlier zone that names another material takes its "
                   "slots in this look (%s)" % ', '.join(map(str, r['lost'])))
            row(zone, entry, 'empty' if r['empty'] else 'lost', why)
            say('warn', 'zone-empty' if r['empty'] else 'zone-shares-slot', "'s %s names %s, which goes on no slot: %s"
                % (WORDS[zone], path, why), zone=zone, material=path)
            continue
        if r['lost']:
            say('warn', 'zone-shares-slot', "'s %s names %s, but its look draws slot%s %s in an earlier zone that names "
                'another material: %s drawn there' % (
                    WORDS[zone], path, '' if len(r['lost']) == 1 else 's', ', '.join(map(str, r['lost'])),
                    'that one is' if len(r['lost']) == 1 else 'those are'), zone=zone, material=path)
        if r['shared']:
            say('note', 'zone-shared', "'s %s names %s: its look draws %s in the same slot%s, so %s %s too (a zone of its "
                'own waits for the split wall, stage M3)' % (
                    WORDS[zone], path, ' and '.join(WORDS[z] for z in r['shared']), '' if len(r['slots']) == 1 else 's',
                    'it shows' if len(r['shared']) == 1 else 'they show', path.split('.')[-1]), zone=zone, material=path)
        twin = (table.get('twins') or {}).get(path) if kind in FRACTURING and 'slot' not in fit else None
        twin = twin if twin and table['entries'].get(twin) is not None else None
        for s in r['slots']:
            slots[s] = dict(slot=s, material=dict(fit['slot']) if 'slot' in fit else dict(path=path),
                            **({'destroyed': dict(path=twin) if twin else None} if kind in FRACTURING else {}))
        how, surface = mapped(kind, zone, entry, fit, mapping)
        if kind == 'fracWall' and zone == 'inside':
            inside = surface
        elif kind == 'fracWall' and how in ('own', 'material'):
            slot_maps.append(dict(face=zone[0], slots=list(r['slots']), surface=surface))
        elif how in ('own', 'material'):
            for role in (('top', 'sides') if kind == 'ground' else (zone,)):
                out_mapping[role] = surface
        row(zone, entry, 'named', '', slots=list(r['slots']), destroyed=twin if kind in FRACTURING else None,
            mapping=how, use=USE[kind], notes=[n['code'] for n in fit['notes']],
            **({'shared': r['shared']} if r['shared'] else {}), **({'label': fit['label']} if fit.get('label') else {}))
    if not slots:
        return out
    out['slots'] = [slots[s] for s in sorted(slots)]
    n = dict(numbers)
    if slot_maps:
        n['slotMapping'] = slot_maps
    if inside:
        n['insideMapping'] = inside
    if out_mapping != mapping:
        n['mapping'] = dict(numbers.get('mapping') or {}, surfaces=out_mapping)
    out['numbers'] = n
    say('note', 'named-material', ' names %s' % '; '.join(
        '%s on its %s' % (f.get('label') or r['path'], WORDS[r['zone']]) for (_, _, f), r in zip(kept, rows) if r['slots']))
    return out


def mapped(kind, zone, entry, fit, mapping):
    """(how, surface) a zone is mapped (the module's words)."""
    if kind == 'fracWall' and zone == 'inside':
        return 'material', inside_mapping(fit)      # (its own repeat, each face by its own plane: KB-153's fix)
    if kind == 'fracWall' and not (zone[:2] in ('A.', 'B.') and zone[2:] in ('surface', 'band')):
        return 'look', None          # (a trim's strips keep their own mapping)
    if 'mapping' in entry:
        return 'own', dict(entry['mapping'])
    role = 'faces' if kind == 'fracWall' else ('top' if kind == 'ground' else zone)
    if mapping.get(role) or (kind == 'ground' and mapping.get('sides')):
        return 'piece', None
    surface = default_mapping(fit)
    return ('material', surface) if surface else ('look', None)


def empty_words(kind, zone):
    if zone.endswith('.band'):
        return "this face's look draws its face in one slot, with no band at its foot: name its surface"
    if zone.endswith('.surface'):
        return 'this face shows no face of its own in its look (its outline there is trims only)'
    return 'its look draws no slot for it'


def zones_of(kind, numbers):
    """{zone: [slots]} of a piece's Build numbers, from its look's recipe (the catalogue's, or a look id's: a look in
    no catalogue is a LookError) and its faces' looks."""
    g = looks.resolved({'kind': kind, 'version': 0, KEY[kind]: numbers})
    n = g[KEY[kind]]
    if kind == 'fracWall':
        own = made_zones.look_zones(kind, frac_wall.look_of(n))
        own_mesh = n['look'].get('mesh') if isinstance(n.get('look'), dict) else None
        others = {}
        for look, _ in wall_profile.other_faces(n.get('sides')).values():
            others[look['mesh']] = made_zones.look_zones(kind, look['recipe'])
        # (and those its faces' trims come from: wall_profile.face_trims)
        for value in wall_profile.face_trims(n.get('trims')).values():
            if value != wall_profile.NO_TRIMS and value[0] is not None:
                others[value[0]['mesh']] = made_zones.look_zones(kind, value[0]['recipe'])
        return made_zones.piece_slots(kind, own, n.get('sides'), others, own_mesh, n.get('trims'))
    R = frac_slab.look_of(n) if kind == 'fracSlab' else ground_shapes.look_of(n)
    return made_zones.piece_slots(kind, made_zones.look_zones(kind, R))


def page_answer(g, table, custom=None):
    """What the page draws a made piece's named zones from (POST /materials/zones.json): dict(kind, slotMapping?,
    insideMapping? (a wall's inside's: frac_wall.mapped_inside), surfaces?, slots [{slot, path} or {slot, asset,
    revision, digest}], rows, zoneHeights? (a wall's: each mapped face zone's heights, _zone_heights)) for its request
    `g` (the record's, zones and all), lowered as the Build lowers it (`custom`: the materials from pictures as the store
    holds them, custom_zones.Captured's form). The page puts the mappings into the numbers it asks its mesh with, and
    the slots' materials on its parts (the records of /materials/records.json, a material from pictures' of
    /assets/material/<id>.json)."""
    kind = g.get('kind') if isinstance(g, dict) else None
    if kind not in KEY or made_materials.problem(g) or not isinstance(g.get(KEY[kind]), dict):
        raise ValueError("a made wall, floor, roof or ground shape of the free form whose materials the editor reads")
    n = made_materials.stripped(g)[KEY[kind]]
    numbers = {k: v for k, v in n.items() if k not in ('plain', 'mappingOrigin', 'slotMapping', 'insideMapping')}
    out = lowered(kind, g, numbers, table, custom)
    surfaces = (out['numbers'].get('mapping') or {}).get('surfaces')

    def slot_of(s):
        m = s['material']
        if 'asset' in m:
            return dict(slot=s['slot'], asset=m['asset'], revision=m['revision'], digest=m['digest'])
        return dict(slot=s['slot'], path=m['path'])
    return dict(kind=kind, slots=[slot_of(s) for s in out['slots']],
                rows=out['rows'], **({'slotMapping': out['numbers']['slotMapping']} if out['numbers'].get('slotMapping') else {}),
                **({'insideMapping': out['numbers']['insideMapping']} if out['numbers'].get('insideMapping') else {}),
                **({'surfaces': surfaces} if surfaces != (numbers.get('mapping') or {}).get('surfaces') else {}),
                **({'zoneHeights': _zone_heights(out['numbers'])} if kind == 'fracWall' and out['numbers'].get('slotMapping') else {}))


def _zone_heights(numbers):
    """[{face, slots, heights [bottom, top] or None}] of a wall's mapped face zones, in the piece's own frame: the heights
    the Build maps each over (frac_wall.zone_heights), where the page stands a zone's texture handles (KB-142)."""
    n = looks.resolved({'kind': 'fracWall', 'version': 0, 'wall': numbers})['wall']
    oz = frac_wall.whole_origin(n)[1]
    out = []
    for m in numbers['slotMapping']:
        try:
            h = frac_wall.zone_heights(n, m['face'], m['slots'])
        except (ValueError, KeyError):
            h = None
        out.append(dict(face=m['face'], slots=list(m['slots']), heights=[h[0] - oz, h[1] - oz] if h else None))
    return out


def _named(entry):
    m = entry.get('material') if isinstance(entry, dict) else None
    if isinstance(m, dict) and 'asset' in m:
        return 'a material from pictures (%s revision %s)' % (m.get('asset'), m.get('revision'))
    return made_materials.path_of(entry) or 'a material'


__all__ = ['ZoneEdits', 'USE', 'default_mapping', 'lowered', 'page_answer', 'zones_of']
