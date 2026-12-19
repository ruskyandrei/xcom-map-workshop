"""Game materials named on a made piece's zones, for the compiler (the asset library plan, 11.1 and 11.2 as its sections
35, 39 and 41 correct them; stage M2's second half).

A free-form wall, floor, roof or ground shape may name a game material by its path on each of its zones
(tools/viewer/made_materials.py: the record's one rule, every side's). The made family (made_edits.free_generated)
hands each such piece here once its numbers are put into the Build's form, and this family:

- leaves to the look's own material, with a warning naming the piece, the zone, the material and the reason, every zone
  the rule leaves (a material from pictures, a zone not offered yet), every material the fitness rule does not offer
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
  sides) by the piece's own surfaces (`mapping`).

The table of materials is the Build's capture (material_source.capture: the compiler's `materials`), or one this family
captures from the library's cache and install when it is given none (the map maker's compile). The report's
`namedMaterials` has a row a zone: {piece, zone, material, status (named | refused | unknown | missing | left | empty
| lost), words, slots, destroyed, mapping (own | piece | material | look), use, notes}, and `namedTable` {indexed, stale,
notes}.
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
WORDS = {'A.surface': "face 1's surface", 'A.band': "face 1's band", 'B.surface': "face 2's surface",
         'B.band': "face 2's band", 'trim': 'trim', 'top': 'top', 'underside': 'underside', 'inside': 'inside faces',
         'caps': 'caps', 'ends': 'ends', 'edges': 'edges', 'sides': 'sides'}


def default_mapping(fit):
    """A tiling material's mapping by default (F-463: its uses' repeat, the made piece's own coordinates set it): its
    repeat in game units along u and v, aligned to the world; None for one that does not tile or has no repeat."""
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
        self.record = None          # (the record being lowered: its rows name it)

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
    def row(self, name, zone, entry, status, words='', **more):
        rec = self.record or {}
        self.rows.append(dict(piece=name, actor=str(rec.get('actor') or '').split('.')[-1] or None, id=rec.get('id'),
                              zone=zone, material=made_materials.path_of(entry) or entry.get('material'),
                              status=status, words=words, **more))

    def lower(self, rec, g, kind, numbers, name, where):
        """The Build's numbers of a made piece whose request `g` (as the record has it) names zones: `numbers` (its
        free numbers put into the Build's form, the zones stripped) with its zones' mappings, and its rows on the
        record (`_materialSlots`, which each of its copies takes: compiler.add); `numbers` itself where it names
        none or none is left."""
        named = made_materials.named(g)
        if not named:
            return numbers
        self.record = rec
        # (the piece by its own name: its label, else its actor)
        name = rec.get('label') or str(rec.get('actor') or name).split('.')[-1]
        left = {zone: (code, words) for zone, code, words in made_materials.left(g)}
        for zone, entry in named:
            if zone in left:
                code, words = left[zone]
                self.row(name, zone, entry, 'left', words)
                self.c.warn(code, "%s's %s names %s: %s" % (name, WORDS[zone], _named(entry), words), zone=zone, **where)
        named = [(z, e) for z, e in named if z not in left]
        if not named:
            return numbers
        table = self.captured()
        if not table.get('indexed'):
            note = (table.get('notes') or [{}])[0]
            for zone, entry in named:
                self.row(name, zone, entry, 'unknown', note.get('words', ''))
            self.c.warn(note.get('code', 'materials-not-scanned'), "%s names game materials on %s: %s" % (
                name, ', '.join(WORDS[z] for z, _ in named), note.get('words', '')), **where)
            return numbers
        try:
            zones, own_mesh = self.zones_of(kind, numbers)
        except (looks.LookError, KeyError, ValueError, TypeError) as error:
            words = ("which slots its zones draw in is not known before the Build measures its look (%s), so it keeps "
                     "its look's own materials" % error)
            for zone, entry in named:
                self.row(name, zone, entry, 'unknown', words)
            self.c.warn('materials-look', '%s names game materials on its zones: %s' % (name, words), **where)
            return numbers
        kept = []
        for zone, entry in named:
            path = made_materials.path_of(entry)
            fit = material_fit.fitness(table['entries'].get(path), USE[kind], table.get('install'))
            if fit['status'] == 'offered':
                kept.append((zone, entry, fit))
                continue
            why = '; '.join(r['words'] for r in fit['reasons']) or fit['status']
            code = fit['reasons'][0]['code'] if fit['reasons'] else fit['status']
            status = 'missing' if code == 'not-indexed' else fit['status']
            self.row(name, zone, entry, status, why, use=USE[kind], reasons=[r['code'] for r in fit['reasons']])
            self.c.warn('material-%s' % status, "%s's %s names %s, which the Build leaves off (the piece keeps its look's "
                        "own material there): %s" % (name, WORDS[zone], path, why), zone=zone, material=path, **where)
        if not kept:
            return numbers
        rows = made_zones.named_slots(zones, [(z, made_materials.path_of(e)) for z, e, _ in kept])
        slots, slot_maps = {}, []
        mapping = dict((numbers.get('mapping') or {}).get('surfaces') or {})
        out_mapping = dict(mapping)
        for (zone, entry, fit), r in zip(kept, rows):
            path = r['path']
            if r['empty'] or not r['slots']:
                why = (self.empty_words(kind, zone) if r['empty'] else "an earlier zone that names another material "
                       "takes its slots in this look (%s)" % ', '.join(map(str, r['lost'])))
                self.row(name, zone, entry, 'empty' if r['empty'] else 'lost', why)
                self.c.warn('zone-empty' if r['empty'] else 'zone-shares-slot', "%s's %s names %s, which goes on no slot: "
                            '%s' % (name, WORDS[zone], path, why), zone=zone, material=path, **where)
                continue
            if r['lost']:
                self.c.warn('zone-shares-slot', "%s's %s names %s, but its look draws slot%s %s in an earlier zone that "
                            'names another material: %s %s there' % (
                                name, WORDS[zone], path, '' if len(r['lost']) == 1 else 's',
                                ', '.join(map(str, r['lost'])), 'that one is' if len(r['lost']) == 1 else 'those are',
                                'drawn'), zone=zone, material=path, **where)
            if r['shared']:
                self.c.note('zone-shared', "%s's %s names %s: its look draws %s in the same slot%s, so %s %s too (a zone "
                            'of its own waits for the split wall, stage M3)' % (
                                name, WORDS[zone], path, ' and '.join(WORDS[z] for z in r['shared']),
                                '' if len(r['slots']) == 1 else 's', 'it shows' if len(r['shared']) == 1 else 'they show',
                                path.split('.')[-1]), zone=zone, material=path, **where)
            twin = (self.table.get('twins') or {}).get(path) if kind in FRACTURING else None
            twin = twin if twin and (self.table['entries'].get(twin) is not None) else None
            for s in r['slots']:
                slots[s] = dict(slot=s, material=dict(path=path), **({'destroyed': dict(path=twin) if twin else None}
                                                                    if kind in FRACTURING else {}))
            how, surface = self.mapped(kind, zone, entry, fit, mapping)
            if kind == 'fracWall' and how in ('own', 'material'):
                slot_maps.append(dict(face=zone[0], slots=list(r['slots']), surface=surface))
            elif how in ('own', 'material'):
                for role in (('top', 'sides') if kind == 'ground' else (zone,)):
                    out_mapping[role] = surface
            self.row(name, zone, entry, 'named', '', slots=list(r['slots']), destroyed=twin if kind in FRACTURING else None,
                     mapping=how, use=USE[kind], notes=[n['code'] for n in fit['notes']],
                     **({'shared': r['shared']} if r['shared'] else {}))
        if not slots:
            return numbers
        rec['_materialSlots'] = [slots[s] for s in sorted(slots)]
        out = dict(numbers)
        if slot_maps:
            out['slotMapping'] = slot_maps
        if out_mapping != mapping:
            out['mapping'] = dict(numbers.get('mapping') or {}, surfaces=out_mapping)
        self.c.note('named-material', '%s names %s' % (name, '; '.join(
            '%s on its %s' % (r['path'], WORDS[r['zone']]) for r in rows if r['slots'])), **where)
        return out

    @staticmethod
    def mapped(kind, zone, entry, fit, mapping):
        """(how, surface) a zone is mapped (the module's words)."""
        if kind == 'fracWall' and zone == 'trim':
            return 'look', None          # (a trim's strips keep their own mapping)
        if 'mapping' in entry:
            return 'own', dict(entry['mapping'])
        role = 'faces' if kind == 'fracWall' else ('top' if kind == 'ground' else zone)
        if mapping.get(role) or (kind == 'ground' and mapping.get('sides')):
            return 'piece', None
        surface = default_mapping(fit)
        return ('material', surface) if surface else ('look', None)

    @staticmethod
    def empty_words(kind, zone):
        if zone.endswith('.band'):
            return "this face's look draws its face in one slot, with no band at its foot: name its surface"
        if zone.endswith('.surface'):
            return 'this face shows no face of its own in its look (its outline there is trims only)'
        return 'its look draws no slot for it'

    def zones_of(self, kind, numbers):
        """({zone: [slots]}, the wall's own look's donor mesh) of the piece's Build numbers, from its look's recipe
        (the catalogue's, or a look id's: a look in no catalogue is a LookError) and its faces' looks."""
        g = looks.resolved({'kind': kind, 'version': 0, KEY[kind]: numbers})
        n = g[KEY[kind]]
        if kind == 'fracWall':
            own = made_zones.look_zones(kind, frac_wall.look_of(n))
            own_mesh = n['look'].get('mesh') if isinstance(n.get('look'), dict) else None
            others = {}
            for look, _ in wall_profile.other_faces(n.get('sides')).values():
                others[look['mesh']] = made_zones.look_zones(kind, look['recipe'])
            return made_zones.piece_slots(kind, own, n.get('sides'), others, own_mesh), own_mesh
        R = frac_slab.look_of(n) if kind == 'fracSlab' else ground_shapes.look_of(n)
        return made_zones.piece_slots(kind, made_zones.look_zones(kind, R)), None


def _named(entry):
    m = entry.get('material') if isinstance(entry, dict) else None
    if isinstance(m, dict) and 'asset' in m:
        return 'a material from pictures (%s revision %s)' % (m.get('asset'), m.get('revision'))
    return made_materials.path_of(entry) or 'a material'


__all__ = ['ZoneEdits', 'default_mapping', 'USE']
